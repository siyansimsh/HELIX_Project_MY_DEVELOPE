// File names and the config digest bind each producer submission to one native session.
Json tdm_usage(Session& s, bool terminal) {
    Json u;
    u.add_child("limits",s.config.get_child("tdm"));
    u.put("limits.sensing_bursts",s.sense_max); u.put("limits.communication_tbs",s.comm_max);
    u.put("limits.total_grids",s.max_grids); u.put("limits.seconds",s.sense_max);
    u.put("used.sensing_bursts",s.senses); u.put("used.communication_tbs",s.comms);
    u.put("used.total_grids",s.rf_grids);
    if(s.joint) u.put("used.joint_bursts",s.joints);
    u.put("started_ns",s.config.get<int64_t>("tdm_deadline_ns")-int64_t(s.config.get<unsigned>("max_seconds"))*1000000000);
    u.put("observed_ns",mono()); u.put("deadline_ns",s.deadline);
    u.put("terminal",terminal); u.put("reason",s.tdm_end);
    return u;
}
void publish_tdm_usage(Session& s, bool terminal) {
    const auto tmp=s.run/"USAGE.tmp";
    campaign_a::exclusive_text(tmp,campaign_a::json_text(tdm_usage(s,terminal)));
    fs::rename(tmp,s.run/"USAGE.json");
    campaign_a::sync_directory(s.run);
}
#include "reservations.hpp"
void check_camera_wave(const Session& s, const Json& job, const Json& wave) {
    const fs::path receipt=job.get<std::string>("encoded.path");
    require(receipt.parent_path()==s.run/"encoder" && !fs::is_symlink(receipt),"TDM_CAMERA_JOB_PATH");
    campaign_a::check_hash(receipt,job.get<std::string>("encoded.sha256"));
    const auto enc=campaign_a::read_json(receipt);
    require(enc.get<std::string>("schema")=="HELIX_RUNTIME_ENCODE_JOB_V1" &&
            enc.get<std::string>("status")=="PASS" && !enc.get<bool>("hardware_accessed") &&
            enc.get<unsigned>("rf_operations")==0,"TDM_CAMERA_ENCODING");
    const auto& waves=enc.get_child("job.waveforms");
    const auto chunk=job.get<unsigned>("chunk");
    require(chunk<waves.size(),"TDM_CAMERA_CHUNK");
    const auto& selected=std::next(waves.begin(),chunk)->second;
    require(job.get<std::string>("role")!="JOINT" || (waves.size()==1 && chunk==0),"JOINT_ONE_TB");
    require(selected.get<std::string>("sha256")==wave.get<std::string>("sha256") &&
            selected.get<std::string>("path")==wave.get<std::string>("path") &&
            selected.get<unsigned>("size_bytes")==97440,"TDM_CAMERA_WAVEFORM");
}
void run_tdm(Session& s, campaign_a::Hardware& hw, Guard& guard, const RunRecord& base, const std::function<Json()>& take_samples) {
    Reservations reservations(s);
    unsigned prepared=0;
    publish_tdm_usage(s,false);
    while(!s.stop_requested()) {
        const unsigned i=s.bursts_finished+1;
        const auto job=s.run/("JOB_"+std::to_string(i)+".json");
        if(!fs::exists(job)) {
            if(fs::exists(s.run/"END.json")) {
                const auto e=campaign_a::read_json(s.run/"END.json");
                require(e.get<std::string>("config_sha256")==s.config_sha &&
                        e.get<unsigned>("completed_jobs")==i-1,"TDM_END_IDENTITY");
                s.tdm_end="INPUT_END";break;
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(1));continue;
        }
        require(!fs::is_symlink(job) && fs::file_size(job)<=16384,"TDM_JOB_PATH");
        const auto source_start=mono();
        std::ifstream jf(job,std::ios::binary);
        std::string body((std::istreambuf_iterator<char>(jf)),{});
        require(!body.empty() && body.size()<=16384,"TDM_JOB_SIZE");
        std::istringstream input(body);
        Json j; boost::property_tree::read_json(input,j);
        Json job_pin; job_pin.put("path",job.string()); job_pin.put("size_bytes",body.size());
        job_pin.put("sha256",sha_bytes(body.data(),body.size()));
        const auto role=j.get<std::string>("role");
        require(j.get<std::string>("schema")=="P3_TDM_JOB_V2" && j.get<unsigned>("index")==i &&
                j.get<std::string>("config_sha256")==s.config_sha && (role=="SENSE" || role=="COMM" || (s.joint && role=="JOINT")),"TDM_JOB_IDENTITY");
        const bool sense=role=="SENSE";
        const bool joint=role=="JOINT";
        s.copies=(sense || joint) ? s.sense_n : 2;
        while (((sense || joint) && s.senses>=s.sense_max) || (!sense && s.comms>=s.comm_max) || s.copies>s.max_grids-s.rf_grids) {
            if(s.stop_requested()) break;
            std::this_thread::sleep_for(std::chrono::milliseconds(10));
        }
        if(!s.room_for_rf()) {s.requested_stop=true;break;}
        const auto wave=j.get_child("waveform");
        require(!sense || wave.get<std::string>("sha256")==s.static_inputs.at(0).get<std::string>("sha256"),"TDM_SENSING_X");
        if(!sense) check_camera_wave(s,j,wave);
        s.stats.erase("grid_index");
        s.stats.put("job_verify_start_ns",source_start);
        s.stats.put("job_verify_end_ns",mono());
        // Reserve all copies before triggerTX. Failed or partially received bursts never refund RF budget.
        if(i>prepared) prepared=prepare_directories(s,i);
        if(!s.room_for_rf()) {s.requested_stop=true;break;}
        if(sense || joint) ++s.senses;
        if(!sense) ++s.comms;
        if(joint) ++s.joints;
        s.rf_grids+=s.copies;
        reservations.charge(s,i,role,job_pin,wave);
        const auto start=mono();
        const auto dir=s.root/("Burst_"+std::to_string(i));
        s.pending_comm=(sense || joint) ? fs::path() : dir;
        s.current_role=role;
        RunRecord record=base;
        record.raw_dir=dir/"raw"; record.transport_dir=dir/"transport";

        for(const char* k: {"drain_sent","drain_timeout","drain_status"}) s.stats.put(k,"UNKNOWN");
        s.stats.put("drain_status_valid",false); s.stats.put("drain_received",0); s.stats.put("drain_raw_grids",0);
        guard.update_limit(s.max_grids);
        run_burst(s,hw,guard,record,dir,&wave);
        hw.disable_rx(); s.rx_enabled=false;
        ++s.bursts_finished; s.last_copies=s.copies;
        Json out=s.stats;
        out.add_child("p3_status_samples",take_samples());
        out.put("schema","P3_TDM_BURST_V2"); out.put("run_id",s.run_id); out.put("mode",s.mode);
        out.put("config_sha256",s.config_sha); out.add_child("job",job_pin);
        out.put("burst",i); out.put("role",role); out.put("replay_copies",s.copies);
        out.put("start_ns",start); out.put("capture_end_ns",mono());
        out.put("status",record.received_packets==s.copies ? "COMPLETE" : "PARTIAL");
        const auto temp=dir/"BURST.tmp";
        if(sense || joint) {
            campaign_a::exclusive_text(temp,campaign_a::json_text(out));
            fs::rename(temp,dir/"BURST.json");
            campaign_a::sync_directory(dir);
        } else {
            out.put("comm_persistence","P3_COMM_GROUP_V1");
            stage_text(temp,campaign_a::json_text(out));
            fs::rename(temp,dir/"CAPTURE.ready.json");
        }
        if(s.empty_stop) {s.requested_stop=true; s.tdm_end="CONSECUTIVE_EMPTY_BURSTS"; break;}
    }
}

// File names and the config digest bind each producer submission to one native session.
Json tdm_usage(Session& s, bool terminal) {
    Json u;
    u.add_child("limits",s.config.get_child("tdm"));
    u.put("used.sensing_bursts",s.senses); u.put("used.communication_tbs",s.comms);
    u.put("used.total_grids",s.rf_grids);
    u.put("started_ns",s.deadline-int64_t(s.config.get<unsigned>("max_seconds"))*1000000000);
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
    require(selected.get<std::string>("sha256")==wave.get<std::string>("sha256") &&
            selected.get<std::string>("path")==wave.get<std::string>("path") &&
            selected.get<unsigned>("size_bytes")==97440,"TDM_CAMERA_WAVEFORM");
}
void run_tdm(Session& s, campaign_a::Hardware& hw, Guard& guard, const RunRecord& base) {
    publish_tdm_usage(s,false);
    while(!s.stop_requested()) {
        if (s.rf_grids==s.max_grids) {s.tdm_end="GRID_LIMIT";break;}
        if (s.comms==s.comm_max && s.senses==s.sense_max) {s.tdm_end="ROLE_LIMITS";break;}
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
        const auto j=campaign_a::read_json(job);
        const auto role=j.get<std::string>("role");
        require(j.get<std::string>("schema")=="P3_TDM_JOB_V2" && j.get<unsigned>("index")==i &&
                j.get<std::string>("config_sha256")==s.config_sha && (role=="SENSE" || role=="COMM"),"TDM_JOB_IDENTITY");
        const bool sense=role=="SENSE";
        s.copies=sense ? s.sense_n : 2;
        if(sense && s.senses==s.sense_max) {s.tdm_end="SENSING_BURST_LIMIT";break;}
        if(!sense && s.comms==s.comm_max) {s.tdm_end="COMM_TB_LIMIT";break;}
        if(s.copies>s.max_grids-s.rf_grids) {s.tdm_end="GRID_LIMIT";break;}
        if(!s.room_for_rf()) {s.requested_stop=true;break;}
        const auto wave=j.get_child("waveform");
        require(!sense || wave.get<std::string>("sha256")==s.static_inputs.at(0).get<std::string>("sha256"),"TDM_SENSING_X");
        if(!sense) check_camera_wave(s,j,wave);
        // Reserve all copies before triggerTX. Failed or partially received bursts never refund RF budget.
        if(sense) ++s.senses; else ++s.comms;
        s.rf_grids+=s.copies;
        publish_tdm_usage(s,false);
        const auto start=mono();
        const auto dir=s.root/("Burst_"+std::to_string(i));
        campaign_a::new_directory(dir);
        RunRecord record=base;
        record.raw_dir=dir/"raw"; record.transport_dir=dir/"transport";
        campaign_a::new_directory(record.raw_dir); campaign_a::new_directory(record.transport_dir);
        for(const char* k: {"drain_sent","drain_timeout","drain_status"}) s.stats.put(k,"UNKNOWN");
        s.stats.put("drain_status_valid",false); s.stats.put("drain_received",0); s.stats.put("drain_raw_grids",0);
        run_burst(s,hw,guard,record,dir,&wave);
        hw.disable_rx(); s.rx_enabled=false;
        ++s.bursts_finished; s.last_copies=s.copies;
        Json out=s.stats;
        out.put("schema","P3_TDM_BURST_V2"); out.put("run_id",s.run_id); out.put("mode",s.mode);
        out.put("config_sha256",s.config_sha); out.add_child("job",descriptor(job));
        out.put("burst",i); out.put("role",role); out.put("replay_copies",s.copies);
        out.put("start_ns",start); out.put("capture_end_ns",mono());
        out.put("status",record.received_packets==s.copies ? "COMPLETE" : "PARTIAL");
        const auto temp=dir/"BURST.tmp";
        campaign_a::exclusive_text(temp,campaign_a::json_text(out));
        fs::rename(temp,dir/"BURST.json");
        campaign_a::sync_directory(dir);
    }
}

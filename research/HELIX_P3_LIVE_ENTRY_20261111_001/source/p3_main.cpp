#define MP4_NO_MAIN
#include "/home/lab609/HELIX_Project_My_Develope/research/HELIX_E1_ATTENUATION_ENTRY_20261108_001/acquisition_001/source/mp4_runner.cpp"
#include "/home/lab609/HELIX_Project_My_Develope/research/HELIX_P3_INTEGRATED_BUILD_20261110_001/host/p3_contract.hpp"
namespace p3_application {
using campaign_a::require;
struct Hardware : bracketed::ApplicationHardware {
 using bracketed::ApplicationHardware::ApplicationHardware;
 std::unique_ptr<p3::Guard> guard;
 unsigned read_ordinal=0;
 template<class Fn> auto guarded(Fn fn)->decltype(fn()) {
  try{return fn();}
  catch(const std::exception& e) {
   auto path=record.result_dir.parent_path()/"P3_STOP.json";
   if(!fs::exists(path)) {
    campaign_a::Json stop;stop.put("contract","P3_CAMPAIGN_FATAL_STOP");
    stop.put("reason",e.what());stop.put("retry_authorized",false);
    campaign_a::exclusive_text(path,campaign_a::json_text(stop));
   }
   throw;
  }
 }
 void preflight() {
  // Validate software profile before inherited initialization touches hardware.
  require(cfg.tx_split==4 && cfg.rx_split==4 && cfg.mod_order==2 && cfg.n_re==145 &&
          cfg.code_rate_x1024==490 && cfg.bandwidth_mode==1 && cfg.rf_center_mhz==4900 && tx.size()==48720 && measured.size()==48720,
          "P3_UNSUPPORTED_SOFTWARE_PROFILE");
  bracketed::ApplicationHardware::preflight();
  guard=std::make_unique<p3::Guard>(
   [&](uint32_t a){return radio->control->read_register(a);},
   [&](uint32_t a,uint32_t v){require(a==p3::Guard::key_addr,"P3_WRITE_ADDRESS");radio->control->p3_write_arm(v);},
   [&](){return monotonic_timestamp_ns()/1000;},
   [&](int64_t us){std::this_thread::sleep_for(std::chrono::microseconds(us));},
   [&](const char* phase,uint32_t raw){
    campaign_a::Json row;row.put("phase",phase);row.put("raw",raw);
    row.put("monotonic_ns",monotonic_timestamp_ns());row.put("ordinal",read_ordinal);
    auto path=record.result_dir.parent_path()/("p3_status_"+std::to_string(read_ordinal++)+".json");
    campaign_a::exclusive_text(path,campaign_a::json_text(row));
   });
  guarded([&](){guard->prepare(p3::Profile{});});
 }
 void transmit(int index) {
  guarded([&](){guard->before_tx();bracketed::ApplicationHardware::transmit(index);});
 }
 void wait_priming_completion_barrier() {
  guarded([&](){bracketed::ApplicationHardware::wait_priming_completion_barrier();
               guard->wait_output_complete("PRIMING_OUTPUT_COMPLETE_BEFORE_RX_ENABLE");});
 }
 campaign_a::Capture receive_and_preserve(int index) {
  // An ordinary receive exception retains its original classification if the
  // output contract completed. A P3/control/save failure is fatal campaign-wide.
  try {
   return guard->receive_then_complete([&](){return bracketed::ApplicationHardware::receive_and_preserve(index);});
  } catch(...) {
   if(guard->stopped())guarded([&]()->campaign_a::Capture{throw;});
   throw;
  }
 }
};
}

extern template void campaign_a::acquire<p3_application::Hardware>(p3_application::Hardware&,campaign_a::Ledger&);
namespace {
constexpr const char* entry_spec_path="/home/lab609/HELIX_Project_My_Develope/research/HELIX_P3_LIVE_ENTRY_20261111_001/p3/acquisition_001/RUNNER_SPEC.json";
constexpr const char* entry_spec_sha="f476dc2d87a4492b0268ba6093830b3195bfde2ad006d79603467f1154a7780c";
constexpr const char* sealed_adapter_sha="2cfa71873e994683f5f3ebe2739852dc59cbe4c67ad462ec25fd9630f841f97f";
using namespace bracketed;
std::string entry_boot(const Json& p) {
    campaign_a::check_hash(entry_spec_path,entry_spec_sha);
    const auto spec=campaign_a::read_json(entry_spec_path);
    const auto boot=spec.get_child("boot_image");
    check_descriptor(boot);check_descriptor(spec.get_child("boot_build_manifest"));
    const auto manifest=campaign_a::read_json(spec.get<std::string>("boot_build_manifest.path"));
    require(same_descriptor(boot,p.get_child("boot_image")) &&
        p.get<std::string>("boot_sha256")==boot.get<std::string>("sha256") &&
        manifest.get<std::string>("boot.path")==boot.get<std::string>("path") &&
        manifest.get<std::string>("boot.sha256")==boot.get<std::string>("sha256") &&
        manifest.get<unsigned long long>("boot.bytes")==boot.get<unsigned long long>("size_bytes"),
        "BOOT_DESCRIPTOR_MISMATCH");
    return boot.get<std::string>("sha256");
}
Json entry_plan(const fs::path& path) {
    const Json p=campaign_a::read_json(path);
    const auto label=p.get<std::string>("rx_split");
    require(label=="SPLIT7_2x", "HARNESS_SPLIT_CONTRACT_ERROR");
    require(p.get<std::string>("task_id")==kApplicationTaskId &&
            p.get<std::string>("case_id")=="MP4_RX72_CHUNK" &&
            p.get<std::string>("boot_sha256")==entry_boot(p) &&
            p.get<int>("budget.processes")==1 && p.get<int>("budget.tx_reservations")==2 &&
            p.get<int>("budget.triggerTX")==2 && p.get<int>("budget.triggerRX")==1 &&
            !p.get<bool>("budget.retry") && !p.get<bool>("execution_authorized"), "MP4 plan/budget mismatch");
    require(p.get<int>("profile.rf_mhz")==4900 && p.get<int>("profile.attenuation_db")==10 &&
            p.get<std::string>("profile.bw")=="BW_MODE_LOW" && p.get<int>("profile.scs_khz")==30 &&
            p.get<int>("profile.n_re")==145 && p.get<std::string>("profile.modulation")=="QPSK" &&
            p.get<int>("profile.rate_x1024")==490 && p.get<int>("profile.ssb_sync")==10392 &&
            p.get<std::string>("profile.tx_split")=="SPLIT7_2x", "canonical profile mismatch");
    require(p.get<std::string>("e1_contract.contract")=="HELIX_E1_ATTENUATION_STATUS_V1" &&
        p.get<std::string>("e1_contract.profile_attenuation_semantics")=="FIXED_TX_PAD_DB" &&
        p.get<std::string>("e1_contract.physical_total_source")=="SESSION_PHYSICAL_SETUP" &&
        p.get<int>("e1_contract.status_reads_per_phase")==13,"E1_PLAN_CONTRACT");
    require(p.get<std::string>("host_application_profile.profile_id")=="HELIX_RX72X_QPSK_BASELINE_V1" &&
            p.get<std::string>("host_application_profile.modulation")=="QPSK" &&
            p.get<int>("host_application_profile.tbs_bytes")==2688 &&
            p.get<int>("host_application_profile.code_blocks")==3,
            "explicit sealed QPSK Host application profile required");
    campaign_a::check_hash(p.get<std::string>("host_application_profile.profile_contract.path"),
                          p.get<std::string>("host_application_profile.profile_contract.sha256"));
    const auto observer_spec=campaign_a::read_json(entry_spec_path);
    require(p.get<std::string>("observer.contract")=="HELIX_LOW_TIME_OBSERVER_BOUND_V1" &&
            same_descriptor(p.get_child("observer.header"),observer_spec.get_child("observer.header")) &&
            p.get<std::string>("observer.dump_position")=="AFTER_ORIGINAL_ACQUIRE_OR_CAUGHT_CLEANUP" &&
            p.get<int>("observer.extra_tx_rx")==0,"OBSERVER_PLAN_SOURCE_BINDING");
    return p;
}

// noinline trampoline has an unresolved relocation to the sealed specialization.
__attribute__((noinline)) void p3_acquire_entry(p3_application::Hardware& io,campaign_a::Ledger& ledger) {
 campaign_a::acquire<p3_application::Hardware>(io,ledger);
}
}
int main(int argc,char** argv) {
    using namespace bracketed;
    try {
        require(argc>=2,"use --offline-layout PLAN OUT BINDING RUN_ID | --execute-reviewed PLAN OUT BINDING SESSION BINARY_SHA RUN_ID");
        const std::string mode=argv[1];
        if(mode=="--entry-identity") { std::cout<<"HELIX_P3_GRID_PRELOAD_E81_001 sealed-object acquire<p3_application::Hardware>\n";return 0; }

        if(mode=="--offline-boot-check") {
            require(argc==4,"use --offline-boot-check PLAN SESSION; NO_BOARD");
            campaign_a::verify_local();const auto p=entry_plan(argv[2]);
            const auto spec=campaign_a::read_json(entry_spec_path);
            campaign_a::check_hash(argv[2],spec.get<std::string>("chunk_plan_sha256."+std::to_string(p.get<int>("chunk_index"))));
            const auto s=campaign_a::read_json(argv[3]);
            require(s.get<std::string>("boot_sha256")==entry_boot(p),"SESSION_BOOT_MISMATCH");
            std::cout << "COMPILED_BOOT_BINDING_PASS_NO_BOARD_NO_AUTHORITY\\n";return 0;
        }
        const bool offline=mode=="--offline-layout";
        require((offline && argc==6) || (mode=="--execute-reviewed" && argc==8),"invalid MP4 arguments; no hardware accessed");
        // argv: mode, plan, run directory, binding receipt, [session, binary SHA,] run ID.
        const auto p=entry_plan(argv[2]);
        const std::string run_id=offline?argv[5]:argv[7];
        require(valid_run_id(run_id),"invalid run ID; no hardware accessed");
        auto host=campaign_a::verify_local();
        for(const std::string key:{"application_plan","measured_waveform","measured_text","expected_tb","priming_waveform"})
            campaign_a::check_hash(p.get<std::string>(key+".path"),p.get<std::string>(key+".sha256"));
        const auto spec=campaign_a::read_json(entry_spec_path);
        const int chunk=p.get<int>("chunk_index");
        const int count=spec.get<int>("total_chunks");
        require(count>=1 && count<=256 && chunk>=0 && chunk<count && p.get<int>("total_chunks")==count,"chunk index/count outside pinned finite plan");
        require(p.get<std::string>("application_plan.sha256")==spec.get<std::string>("application_plan.sha256"),"application plan binding mismatch");
        campaign_a::check_hash(argv[2],spec.get<std::string>("chunk_plan_sha256."+std::to_string(chunk)));
        host.put("provenance.tx.path",p.get<std::string>("measured_text.path"));
        host.put("provenance.tx.sha256",p.get<std::string>("measured_text.sha256"));
        auto cfg=config(host,run_id,argc,argv);
        cfg.boot_image_sha256=entry_boot(p);
        const fs::path out=fs::absolute(argv[3]);
        const auto binding=campaign_a::read_json(argv[4]);
        require(binding.get<std::string>("case_id")==p.get<std::string>("case_id") &&
                binding.get<std::string>("run_id")==run_id &&
                fs::path(binding.get<std::string>("output_root")).lexically_normal()==out.lexically_normal() &&
                binding.get<std::string>("plan_sha256")==::sha256_file(argv[2]) &&
                binding.get<bool>("offline")==offline &&
                fs::is_directory(out) && !fs::exists(out/"engine"),"MP4 binding or output reuse rejected");
        std::string authority_sha="OFFLINE_NO_AUTHORITY";
        if (!offline) {
            // Chunk plans are pinned for offline and live dispatch above.
            const auto session=campaign_a::read_json(argv[5]);
            require(session.get<bool>("live_execution_authorized",false) && !session.get<bool>("test_fixture",false) &&
                !session.get<bool>("offline_fixture",false) && !session.get<bool>("mock_only",false),"LIVE_NOT_EXECUTED: new non-fixture authorization required");
            campaign_a::check_hash(session.get<std::string>("run_context.path"),session.get<std::string>("run_context.sha256"));
            campaign_a::check_hash(session.get<std::string>("acquisition_binding.path"),session.get<std::string>("acquisition_binding.sha256"));
            const auto context=campaign_a::read_json(session.get<std::string>("run_context.path"));
            const auto acquisition=campaign_a::read_json(session.get<std::string>("acquisition_binding.path"));
            require(context.get<std::string>("contract")=="HELIX_QPSK_LIVE_RUN_CONTEXT_V1" &&
                context.get<std::string>("task_id")==kApplicationTaskId &&
                valid_run_id(context.get<std::string>("batch_id")) &&
                context.get<std::string>("batch_id").size()<=58 &&
                context.get<std::string>("batch_id")==session.get<std::string>("batch_id") &&
                context.get<std::string>("application_plan.sha256")==p.get<std::string>("application_plan.sha256") &&
                context.get<std::string>("acquisition_binding.sha256")==session.get<std::string>("acquisition_binding.sha256") &&
                acquisition.get<std::string>("spec.sha256")==entry_spec_sha &&
                acquisition.get<std::string>("binary.sha256")==cfg.runner_sha256,
                "new acquisition/run context identity mismatch");
            check_parent_authority(session,context,p);
            cfg.attenuation_db=validate_e1_setup(session.get_child("e1_setup"));
            cfg.attenuator_id="E1_TX10_RX"+std::to_string(session.get<int>("e1_setup.rx_added_pad_db"))+"_"+
                session.get<std::string>("e1_setup.phase");
            cfg.run_note+=" E1 physical phase="+session.get<std::string>("e1_setup.phase")+
                "; TX pad=10 dB; RX added="+std::to_string(session.get<int>("e1_setup.rx_added_pad_db"))+
                " dB; total="+std::to_string(cfg.attenuation_db)+" dB; first-read status enabled.";
            int matched=0;
            for(const auto& item:context.get_child("chunks")) {
                const auto& c=item.second;
                if(c.get<int>("wire_index")==chunk) {
                    require(c.get<std::string>("attempt_id")==run_id && c.get<std::string>("capture_root")==out.string() &&
                        c.get<std::string>("plan.sha256")==::sha256_file(argv[2]),"run context child mismatch"); ++matched;
                }
            }
            require(matched==1,"run context child missing/duplicate");
            const char* fd_text=std::getenv("HELIX_MP4_LOCK_FD");
            require(fd_text && ::fcntl(std::stoi(fd_text),F_GETFD)!=-1,"batch board lock descriptor required");
            require(::geteuid()!=0,"acquisition must run as the operator, not root");
            const auto lock_path=fs::canonical(std::string("/proc/self/fd/")+fd_text);
            require(lock_path==fs::path("/home/lab609/HELIX_Project_My_Develope/research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_A01_RX73_REUSABLE_ENTRY_AND_SINGLE_RECHECK_001/A01_BOARD_EXCLUSIVE.lock") &&
                ::flock(std::stoi(fd_text),LOCK_EX|LOCK_NB)==0,"shared board lock is not held");
            const auto observer=campaign_a::read_json(out/"observability/PCAP_OBSERVER.json");
            const int capture_pid=observer.get<int>("actual_pid");
            require(observer.get<std::string>("run_id")==run_id && !observer.get<bool>("offline") &&
                observer.get<std::string>("pcap_path")==binding.get<std::string>("pcap_path") &&
                observer.get<std::string>("command_line").find("-w "+binding.get<std::string>("pcap_path"))!=std::string::npos &&
                capture_pid>1 && ::kill(capture_pid,0)==0,"passive full-UDP recorder must be armed before board access");
            const auto batch=campaign_a::read_json(session.get<std::string>("batch_claim_path"));
            require(batch.get<std::string>("batch_id")==session.get<std::string>("batch_id") &&
                batch.get<std::string>("authorization_sha256")==session.get<std::string>("batch_authorization_sha256") &&
                batch.get<std::string>("chunk_run_ids."+std::to_string(chunk))==run_id,"batch claim association mismatch");
            require(cfg.runner_sha256==argv[6] && session.get<std::string>("runner_sha256")==cfg.runner_sha256 &&
                    session.get<std::string>("plan_sha256")==::sha256_file(argv[2]) &&
                    session.get<std::string>("task_id")==kApplicationTaskId &&
                    session.get<std::string>("case_id")==p.get<std::string>("case_id") &&
                    session.get<std::string>("run_id")==run_id &&
                    fs::path(session.get<std::string>("output_root")).lexically_normal()==out.lexically_normal() &&
                    session.get<std::string>("boot_sha256")==cfg.boot_image_sha256 &&
                    session.get<bool>("live_execution_authorized"),"current MP4 authorization required");
            for(const std::string key:{"boot_identity_confirmed","e1_physical_setup_confirmed","board_exclusive","dedicated_network_ready","uart_ready"})
                require(session.get<bool>(key),"operator field missing: "+key);
            for(const std::string key:{"processes","tx_reservations","triggerTX","triggerRX"})
                require(session.get<int>("budget."+key)==p.get<int>("budget."+key),"authorized budget mismatch");
            require(!session.get<bool>("budget.retry"),"retry forbidden");
            cfg.boot_session_id=session.get<std::string>("session_id");
            require(cfg.boot_session_id.size()>=6 && cfg.boot_session_id.find("PENDING")==std::string::npos &&
                cfg.boot_session_id.find("YOUR_")==std::string::npos &&
                cfg.boot_session_id.find("EXAMPLE")==std::string::npos,"session not attested");
            require(out.lexically_normal()==live_output_for(run_id),"live output is not the run-ID-bound result path");
            cfg.network_interface=p.get<std::string>("network_interface");
            require(cfg.network_interface=="enp2s0","fixed NIC mismatch");
            authority_sha=::sha256_file(argv[5]);
            // Each run gets a persistent single-use claim. The campaign-wide advisory lock
            // is held by live_capture.sh so different run IDs cannot control the board together.
            Json claim;
            claim.put("task_id",kApplicationTaskId); claim.put("case_id",p.get<std::string>("case_id"));
            claim.put("run_id",run_id); claim.put("output_root",out.string());
            claim.put("session_authorization_sha256",authority_sha); claim.put("runner_sha256",cfg.runner_sha256);
            claim.put("session_id",cfg.boot_session_id);
            claim.put("boot_sha256",cfg.boot_image_sha256);
            claim.put("processes",session.get<int>("budget.processes"));
            claim.put("tx_reservations",session.get<int>("budget.tx_reservations"));
            claim.put("triggerTX",session.get<int>("budget.triggerTX"));
            claim.put("triggerRX",session.get<int>("budget.triggerRX"));
            claim.put("retry",session.get<bool>("budget.retry"));
            claim.put("consumed_before_board_access",true);
            campaign_a::exclusive_text(out/"RUN_CLAIM.json",campaign_a::json_text(claim));
            cfg.dry_run=false;
            // An existing session is allowed; never manufacture a fresh-boot claim.
            cfg.fresh_boot_confirmed=session.get<bool>("fresh_boot_confirmed",false);
            std::signal(SIGINT,campaign_a::stop_signal); std::signal(SIGTERM,campaign_a::stop_signal);
        }
        campaign_a::new_directory(out/"engine");
        auto record=campaign_a::make_record(cfg,host,out/"engine"); record.rx_bytes_per_packet=97440;
        if(offline) {
            record.capture_status="OFFLINE_CONFIG_ONLY_NO_ACQUISITION";
            record.finished_local=timestamp_string(); write_manifest_alias(cfg,record,p);
            Json audit;
            audit.put("status","MP4_RX72_CHUNK_CONFIG_DISPATCH_PASS_NO_NETWORK");
            audit.put("case_id",p.get<std::string>("case_id")); audit.put("rx_split","SPLIT7_2x");
            audit.put("rx_bytes",cfg.expected_rx_bytes_per_packet); audit.put("ssb_sync",10392);
            audit.put("priming",cfg.warmup_packets); audit.put("measured",cfg.packets);
            audit.put("actual_board_commands",0); audit.put("actual_TX",0);
            audit.put("chunk_index",chunk); audit.put("total_chunks",count);
            audit.put("native_initialization_modulation","QPSK"); audit.put("host_application_modulation","QPSK");
            audit.put("host_tbs_bytes",2688); audit.put("host_code_blocks",3);
            audit.put("application_plan_sha256",p.get<std::string>("application_plan.sha256"));
            audit.put("measured_waveform_sha256",p.get<std::string>("measured_waveform.sha256"));
            audit.put("priming_waveform_sha256",p.get<std::string>("priming_waveform.sha256"));
            audit.put("plan_sha256",::sha256_file(argv[2]));
            campaign_a::exclusive_text(out/"ACQUISITION_CONFIG.json",campaign_a::json_text(audit));
            return 0;
        }
        campaign_a::Ledger ledger(out/"engine/budget.jsonl",run_id,entry_spec_sha,authority_sha);
        std::ofstream log(record.log_path); require(log.is_open(),"run log unavailable");
        std::string error; record.capture_status="running";
        low_time::start(p.get<std::string>("priming_waveform.sha256").c_str(),p.get<std::string>("measured_waveform.sha256").c_str());
        require(!fs::exists(out/"P3_STOP.json"),"P3_STOP_ALREADY_PRESENT");
        const auto session_for_stop=campaign_a::read_json(argv[5]);
        const fs::path campaign_root=fs::path(session_for_stop.get<std::string>("e1_campaign.path")).parent_path();
        require(!fs::exists(campaign_root/"STOP.json"),"P3_CAMPAIGN_STOPPED");
        Json dispatch;dispatch.put("adapter","p3_application::Hardware");dispatch.put("sealed_object_sha256",sealed_adapter_sha);
        dispatch.put("entry","sealed acquire specialization");dispatch.put("runner_sha256",cfg.runner_sha256);
        campaign_a::exclusive_text(out/"P3_ADAPTER_DISPATCH.json",campaign_a::json_text(dispatch));
        p3_application::Hardware io(cfg,record,log,p);
        try { p3_acquire_entry(io,ledger); record.capture_status="complete"; }
        catch(const std::exception& e) {
            error=e.what();
            try { io.observe_after_if_missing(); } catch(const std::exception& x) { error+="; post-experiment observation failed: ";error+=x.what(); }
            record.error_message=error; record.capture_status="failed";
        }
        try {io.status.finalize();}
        catch(const std::exception& e) {
            error+="; E1 status receipt persistence failed: ";error+=e.what();
            record.error_message=error;record.capture_status="failed";
        }
        low_time::stop();
        (void)low_time::write_csv((out/"LOW_TIME_OBSERVER.csv").string());
        record.nic_end=capture_nic_snapshot(cfg.network_interface);
        record.finished_local=timestamp_string(); write_manifest_alias(cfg,record,p);
        log.flush(); fsync_file(record.log_path);
        return error.empty()?0:2;
    } catch(const std::exception& e) { std::cerr<<"MP4_STOP_NO_RETRY: "<<e.what()<<'\n';return 1; }
}

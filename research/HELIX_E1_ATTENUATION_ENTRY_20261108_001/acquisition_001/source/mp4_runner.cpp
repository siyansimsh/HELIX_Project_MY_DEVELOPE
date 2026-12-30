// RX72 dispatch of the sealed reusable acquisition; only split/length and identity binding change.
#include "../observer.hpp"
#include "sealed_runner_base.inc"
#include "e1_status.hpp"
#include <sys/file.h>
#include <ctime>
#include <iomanip>
namespace bracketed {
inline constexpr const char* kApplicationTaskId="HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001";
namespace fs = std::filesystem;
using campaign_a::Capture;
using campaign_a::Json;
using campaign_a::require;
using ::RunRecord;
using ::RunnerConfig;
const fs::path kLiveOutputParent = "/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001";
bool valid_run_id(const std::string& value) {
    if (value.empty() || value.size() > 64) return false;
    for (const unsigned char c : value)
        if (!((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
              (c >= '0' && c <= '9') || c == '_' || c == '-')) return false;
    return true;
}
fs::path live_output_for(const std::string& run_id) {
    require(valid_run_id(run_id), "invalid run ID");
    return (kLiveOutputParent / run_id).lexically_normal();
}
void check_descriptor(const Json& d) {
    const fs::path path=d.get<std::string>("path");
    require(path.is_absolute() && !fs::is_symlink(path) && fs::is_regular_file(path) &&
        fs::file_size(path)==d.get<uintmax_t>("size_bytes"),"PARENT_AUTH_DESCRIPTOR");
    campaign_a::check_hash(path,d.get<std::string>("sha256"));
}
bool same_descriptor(const Json& a,const Json& b) {
    return a.get<std::string>("path")==b.get<std::string>("path") &&
        a.get<std::string>("sha256")==b.get<std::string>("sha256") &&
        a.get<uintmax_t>("size_bytes")==b.get<uintmax_t>("size_bytes");
}
int validate_e1_setup(const Json& setup) {
    const auto phase=setup.get<std::string>("phase");
    require(phase=="A10" || phase=="B20" || phase=="APRIME10","E1_SETUP_PHASE");
    const int added=phase=="B20"?10:0;
    require(setup.get<int>("tx_pad_db")==10 && setup.get<int>("rx_added_pad_db")==added &&
        setup.get<int>("total_attenuation_db")==10+added && setup.get<bool>("physical_confirmed") &&
        setup.get<bool>("tx_stopped_for_rewire"),"E1_PHYSICAL_SETUP_INCONSISTENT");
    return 10+added;
}
int validate_e1_physical_binding(const Json& auth,const Json& session) {
    const auto& a=auth.get_child("physical_setup");
    const auto& s=session.get_child("physical_setup");
    check_descriptor(a);check_descriptor(s);
    require(same_descriptor(a,s),"E1_SETUP_DESCRIPTOR_BINDING");
    const fs::path path=a.get<std::string>("path");
    require(path.is_absolute() && !fs::is_symlink(path) && fs::is_regular_file(path),"E1_SETUP_FILE");
    campaign_a::check_hash(path,a.get<std::string>("sha256"));
    const auto physical=campaign_a::read_json(path);
    require(physical.get<std::string>("contract")=="HELIX_E1_PHYSICAL_SETUP_V1" &&
        physical.get<std::string>("mode")=="CONDUCTED" &&
        physical.get_child("e1_setup")==auth.get_child("e1_setup") &&
        physical.get_child("e1_setup")==session.get_child("e1_setup"),"E1_SETUP_AUTH_SESSION_BINDING");
    const int total=validate_e1_setup(physical.get_child("e1_setup"));
    require(physical.get<int>("actual_external_attenuation_db")==total,"E1_SETUP_TOTAL_BINDING");
    return total;
}
void check_batch_budget(const Json& x,int total) {
    require(total>=1 && total<=256 && x.get<int>("acquisition_processes")==total &&
        x.get<int>("persistent_matlab_processes")==1 && x.get<int>("tx_reservations")==2*total &&
        x.get<int>("triggerTX")==2*total && x.get<int>("triggerRX")==total &&
        x.get<int>("retries")==0,"PARENT_AUTH_BUDGET");
}
void check_parent_authority(const Json& session,const Json& context,const Json& plan) {
    const auto& auth_d=context.get_child("batch_authorization");
    const auto& claim_d=context.get_child("batch_claim");
    check_descriptor(auth_d); check_descriptor(claim_d);
    const auto auth=campaign_a::read_json(auth_d.get<std::string>("path"));
    const auto claim=campaign_a::read_json(claim_d.get<std::string>("path"));
    require(auth.get<std::string>("contract")=="HELIX_QPSK_BOUNDED_LIVE_AUTHORIZATION_V1" &&
        auth.get<bool>("live_execution_authorized",false) && !auth.get<bool>("test_fixture",false) &&
        !auth.get<bool>("offline_fixture",false) && !auth.get<bool>("mock_only",false) &&
        auth.get<std::string>("task_id")==kApplicationTaskId &&
        auth.get<std::string>("batch_id")==context.get<std::string>("batch_id") &&
        auth.get<std::string>("batch_id")==session.get<std::string>("batch_id"),"PARENT_AUTH_INACTIVE_OR_CONTRACT");
    const int total=plan.get<int>("total_chunks");
    require(total>=1 && total<=256,"PARENT_TOTAL_CHUNKS");
    check_batch_budget(auth.get_child("budget"),total);
    const std::string expiry=auth.get<std::string>("expires_utc");
    require(expiry.size()==20 && expiry[4]=='-' && expiry[7]=='-' && expiry[10]=='T' && expiry[13]==':' && expiry[16]==':' && expiry[19]=='Z',"PARENT_AUTH_EXPIRY_FORMAT");
    for(size_t i=0;i<expiry.size();++i)
        if(i!=4 && i!=7 && i!=10 && i!=13 && i!=16 && i!=19)
            require(expiry[i]>='0' && expiry[i]<='9',"PARENT_AUTH_EXPIRY_FORMAT");
    std::tm parsed{}; std::istringstream input(expiry); input >> std::get_time(&parsed,"%Y-%m-%dT%H:%M:%SZ");
    require(!input.fail(),"PARENT_AUTH_EXPIRY_FORMAT");
    const std::time_t deadline=::timegm(&parsed); std::tm normalized{};
    require(::gmtime_r(&deadline,&normalized)!=nullptr,"PARENT_AUTH_EXPIRY_FORMAT");
    char roundtrip[32]{}; require(std::strftime(roundtrip,sizeof(roundtrip),"%Y-%m-%dT%H:%M:%SZ",&normalized)>0 && expiry==roundtrip,"PARENT_AUTH_EXPIRY_FORMAT");
    require(deadline>std::time(nullptr),"PARENT_AUTH_EXPIRED");
    require(auth.get<std::string>("session_id")==session.get<std::string>("session_id") &&
        auth.get<std::string>("session_id").size()>=6 && auth.get<std::string>("session_id").find("PENDING")==std::string::npos &&
        auth.get<std::string>("boot_sha256")==plan.get<std::string>("boot_sha256") &&
        auth.get<std::string>("uart_log")==session.get<std::string>("uart_log"),"PARENT_AUTH_SESSION_OR_SETUP");
    for(const std::string key:{"boot_identity_confirmed","e1_physical_setup_confirmed","board_exclusive","dedicated_network_ready","uart_ready"})
        require(auth.get<bool>(key) && session.get<bool>(key),"PARENT_AUTH_SESSION_OR_SETUP");
    (void)validate_e1_physical_binding(auth,session);
    const auto& proposal_d=auth.get_child("proposal"); check_descriptor(proposal_d);
    const auto proposal=campaign_a::read_json(proposal_d.get<std::string>("path"));
    require(proposal.get<std::string>("contract")=="HELIX_QPSK_BOUNDED_LIVE_PROPOSAL_V1" &&
        !proposal.get<bool>("execution_authorized") && proposal.get<std::string>("task_id")==kApplicationTaskId &&
        proposal.get<std::string>("batch_id")==auth.get<std::string>("batch_id") &&
        same_descriptor(proposal.get_child("application_plan"),plan.get_child("application_plan")) &&
        same_descriptor(proposal.get_child("acquisition_binding"),session.get_child("acquisition_binding")) &&
        same_descriptor(proposal.get_child("profile_contract"),context.get_child("profile_contract")) &&
        proposal.get_child("chunks")==context.get_child("chunks") &&
        auth.get<std::string>("output_root")==proposal.get<std::string>("output_root") &&
        fs::path(auth.get<std::string>("output_root"))==kLiveOutputParent/auth.get<std::string>("batch_id") &&
        fs::path(session.get<std::string>("run_context.path"))==fs::path(auth.get<std::string>("output_root"))/"RUN_CONTEXT.json" &&
        context.get<std::string>("execution_scope")=="LIVE_CAPTURE_CANDIDATE","PARENT_PROPOSAL_BINDING");
    check_batch_budget(proposal.get_child("budget"),total);
    int order=0;for(const auto& i:proposal.get_child("order")) require(i.second.get_value<int>()==order++,"PARENT_PROPOSAL_ORDER");
    require(order==total,"PARENT_PROPOSAL_ORDER");
    check_batch_budget(claim.get_child("budget"),total);
    require(claim.get<std::string>("batch_id")==session.get<std::string>("batch_id") &&
        claim.get<std::string>("authorization_sha256")==auth_d.get<std::string>("sha256") &&
        session.get<std::string>("batch_authorization_sha256")==auth_d.get<std::string>("sha256") &&
        session.get<std::string>("batch_claim_path")==claim_d.get<std::string>("path") &&
        same_descriptor(claim.get_child("proposal"),proposal_d) && claim.get<bool>("consumed_before_board_access"),"PARENT_CLAIM_BINDING");
    int chunks=0;for(const auto& pair:context.get_child("chunks")) {
        const auto& c=pair.second; const int i=c.get<int>("wire_index");
        require(i==chunks++ && i<total && c.get<std::string>("attempt_id")==session.get<std::string>("batch_id")+"_C"+std::to_string(i) &&
            claim.get<std::string>("chunk_run_ids."+std::to_string(i))==c.get<std::string>("attempt_id"),"PARENT_CLAIM_BINDING");
    }
    require(chunks==total && static_cast<int>(claim.get_child("chunk_run_ids").size())==total,"PARENT_CLAIM_BINDING");
    const fs::path ready_path=fs::path(proposal_d.get<std::string>("path")).parent_path()/"OFFLINE_READINESS.json";
    std::ifstream ready_seal(ready_path.string()+".sha256");std::string ready_sha;ready_seal >> ready_sha;
    campaign_a::check_hash(ready_path,ready_sha);const auto ready=campaign_a::read_json(ready_path);
    require(ready.get<std::string>("status")=="MP4_QPSK_BWLOW_LIVE_ADAPTER_READY" &&
        same_descriptor(ready.get_child("proposal"),proposal_d),"PARENT_READINESS_BINDING");
}

std::string validated_boot(const Json& p) {
    campaign_a::check_hash(campaign_a::kSpecPath,campaign_a::kSpecSha256);
    const auto spec=campaign_a::read_json(campaign_a::kSpecPath);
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
Json plan(const fs::path& path) {
    const Json p=campaign_a::read_json(path);
    const auto label=p.get<std::string>("rx_split");
    require(label=="SPLIT7_2x", "HARNESS_SPLIT_CONTRACT_ERROR");
    require(p.get<std::string>("task_id")==kApplicationTaskId &&
            p.get<std::string>("case_id")=="MP4_RX72_CHUNK" &&
            p.get<std::string>("boot_sha256")==validated_boot(p) &&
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
    const auto observer_spec=campaign_a::read_json(campaign_a::kSpecPath);
    require(p.get<std::string>("observer.contract")=="HELIX_LOW_TIME_OBSERVER_BOUND_V1" &&
            same_descriptor(p.get_child("observer.header"),observer_spec.get_child("observer.header")) &&
            p.get<std::string>("observer.dump_position")=="AFTER_ORIGINAL_ACQUIRE_OR_CAUGHT_CLEANUP" &&
            p.get<int>("observer.extra_tx_rx")==0,"OBSERVER_PLAN_SOURCE_BINDING");
    return p;
}
RunnerConfig config(const Json& host,const std::string& run_id,int argc,char** argv) {
    auto cfg=campaign_a::fixed_config(host,argc,argv,1);
    cfg.experiment_name=kApplicationTaskId;
    cfg.experiment_protocol=campaign_a::kProtocolId;
    cfg.replicate_id=run_id;
    cfg.sequence_position=1; cfg.arm_rx_before_tx=false; cfg.rx_prearm_settle_us=0;
    cfg.attenuation_db=10; cfg.attenuator_id="operator_attested_10dB_replaces_20dB";
    cfg.rx_split=SPLIT_7_2x; cfg.expected_rx_bytes_per_packet=97440;
    cfg.run_note="Application chunk; canonical successor ssb_sync10392; original order A; no PRE/POST, no retry. Historical Host receipt provides format only.";
    return cfg;
}
void write_manifest_alias(const RunnerConfig& cfg, RunRecord& record, const Json& plan) {
    write_manifest(cfg, record);
    const fs::path original = record.result_dir / "engine_manifest.json";
    // Preserve every original JSON value/type; property_tree is used only for the new metadata object.
    std::ifstream input(original); std::ostringstream saved; saved << input.rdbuf(); input.close();
    const std::string original_text=saved.str(); const auto open=original_text.find_first_not_of(" \r\n\t");
    require(open!=std::string::npos && original_text[open]=='{',"manifest object missing");
    Json metadata; metadata.add_child("host_application_profile",plan.get_child("host_application_profile"));
    Json observer_metadata=plan.get_child("observer");
    observer_metadata.put("run_id",cfg.replicate_id);
    observer_metadata.put("output_root",record.result_dir.parent_path().string());
    observer_metadata.put("record_count",low_time::state.used);
    observer_metadata.put("overflow_count",low_time::state.overflow);
    observer_metadata.put("observation_error",low_time::state.observation_error);
    const auto observer_trace=record.result_dir.parent_path()/"LOW_TIME_OBSERVER.csv";
    const auto observer_clock_meta=fs::path(observer_trace.string()+".meta.json");
    observer_metadata.put("status",cfg.dry_run?"NOT_RUN_OFFLINE":
        low_time::state.observation_error?"DUMP_FAILED":low_time::state.overflow?"INCOMPLETE_OVERFLOW":
        fs::is_regular_file(observer_trace)&&fs::is_regular_file(observer_clock_meta)?"COLLECTED_HOST_ONLY":"MISSING_TRACE");
    if(!cfg.dry_run) {
        try {
            for(const auto& item:std::vector<std::pair<std::string,fs::path>>{{"trace",observer_trace},{"clock_metadata",observer_clock_meta}}) {
                if(fs::is_regular_file(item.second)) {
                    Json d;d.put("path",item.second.string());d.put("sha256",::sha256_file(item.second));d.put("size_bytes",fs::file_size(item.second));
                    observer_metadata.add_child(item.first,d);
                }
            }
        } catch(const std::exception& e) { observer_metadata.put("status","OBSERVATION_METADATA_ERROR");observer_metadata.put("metadata_error",e.what()); }
    }
    metadata.add_child("low_time_observer",observer_metadata);
    const std::string inserted=campaign_a::json_text(metadata); const auto close=inserted.find_last_of('}');
    require(close!=std::string::npos,"Host metadata serialization failed");
    { std::ofstream output(original,std::ios::trunc); require(output.is_open(),"manifest update failed");
      output << inserted.substr(0,close) << "," << original_text.substr(open+1); }
    fsync_file(original);
    const fs::path alias = record.result_dir / "manifest.json";
    require(fs::is_regular_file(original) && !fs::exists(alias),
        "engine manifest missing or decoder alias already exists");
    require(fs::copy_file(original, alias, fs::copy_options::none),
        "could not create fixed-decoder manifest alias");
    fsync_file(alias);
    require(::sha256_file(original) == ::sha256_file(alias),
        "decoder manifest alias is not byte-identical");
}

void copy_pinned(const fs::path& source, const fs::path& target,
                 const std::string& sha) {
    campaign_a::check_hash(source, sha);
    require(!fs::exists(target) &&
            fs::copy_file(source, target, fs::copy_options::none),
        "review fixture copy failed");
    campaign_a::check_hash(target, sha);
}

struct ApplicationHardware : campaign_a::Hardware {
    e1_status::Collector status;
    bool legacy_after_attempted=false;

    void preflight() {
        record.network_interface = cfg.network_interface;
        require(resolve_network_interface(cfg.ip) == cfg.network_interface,
            "route does not match approved runtime NIC");
        record.nic_start = capture_nic_snapshot(cfg.network_interface);
        require(record.nic_start.valid, "NIC counters unavailable before acquisition");
        record.network_mtu = static_cast<int>(read_unsigned_file(
            fs::path("/sys/class/net") / cfg.network_interface / "mtu", "RX route MTU"));
        require(record.network_mtu >= 8220,
            "RX route MTU cannot carry configured UDP traffic");
        validate_stale_udp_prebind(record);
        radio = std::make_unique<helix::helix>(cfg.ip.c_str());
        configure_platform(cfg, record, *radio, log);
        radio->control->load_SSB(ssb);
        verify_ssb_lbm_registers(ssb.size(), record, *radio, log);
        require(radio->control->get_num_of_rx_bytes(cfg.rx_split) == 97440,
            "actual RX72 byte contract mismatch");
        drain_bound_receive_queues_or_throw(record, *radio, log);
        const fs::path run_root = record.result_dir.parent_path();
        const auto read_reg = [&](std::uint32_t address) {
            return radio->control->read_register(address);
        };
        helix_rfdc_successor::capture_canonical_config(
            run_root / "config_baseline_post_program.tsv", read_reg, true);
        write_log(log, "POST_PROGRAM_CONFIG_BASELINE_PASS");
        status.collect(e1_status::kBaseline,read_reg);
        write_log(log,"E1_FIRST_READ_BASELINE_COMPLETE_BEFORE_PRIMING");
    }

    std::vector<int16_t> measured;
    static std::vector<int16_t> binary(const fs::path& path) {
        require(fs::file_size(path)==97440,"application waveform size mismatch");
        std::ifstream input(path,std::ios::binary);std::vector<int16_t> values(48720);
        input.read(reinterpret_cast<char*>(values.data()),97440);
        require(input.good(),"application waveform read failed");return values;
    }
    ApplicationHardware(RunnerConfig& c,RunRecord& r,std::ofstream& l,const Json& plan)
        : campaign_a::Hardware(c,r,l), status(r.result_dir.parent_path(),c.replicate_id,c.boot_session_id),
          measured(binary(plan.get<std::string>("measured_waveform.path"))) {
        tx=binary(plan.get<std::string>("priming_waveform.path"));
    }
    void transmit(int index) {
        if(index>=0) tx.swap(measured);
        campaign_a::Hardware::transmit(index);
    }
    void arm_priming_completion_barrier() {
        status.ensure_can_transmit();
        require(!campaign_a::interrupted,"E1_INTERRUPTED_BEFORE_PRIMING");
        campaign_a::Hardware::arm_priming_completion_barrier();
    }
    void enable_rx() {
        status.ensure_can_transmit();
        require(!campaign_a::interrupted,"E1_INTERRUPTED_BEFORE_RX_ENABLE");
        campaign_a::Hardware::enable_rx();
    }
    Capture receive_and_preserve(int index) {
        return status.receive_then_snapshot(
            [&](){return campaign_a::Hardware::receive_and_preserve(index);},
            [&](std::uint32_t address){return radio->control->read_register(address);});
    }
    void observe_after_measured() {
        require(status.post_complete() && !status.stopped(),"E1_POST_STATUS_REQUIRED_BEFORE_LEGACY_OBSERVER");
        require(!legacy_after_attempted,"E1_LEGACY_OBSERVER_RETRY_FORBIDDEN");
        legacy_after_attempted=true;
        campaign_a::Hardware::observe_after_measured();
    }
    void observe_after_if_missing() {
        // No fallback first-read: failed/lost reads may already have consumed COR
        // evidence. Preserve the legacy observer's original exception ordering
        // only when the new post snapshot completed without a control failure.
        if(status.post_complete() && !status.stopped() && !legacy_after_attempted && radio)
            observe_after_measured();
    }
};
} // namespace bracketed

#ifndef MP4_NO_MAIN
int main(int argc,char** argv) {
    using namespace bracketed;
    try {
        require(argc>=2,"use --offline-layout PLAN OUT BINDING RUN_ID | --execute-reviewed PLAN OUT BINDING SESSION BINARY_SHA RUN_ID");
        const std::string mode=argv[1];
        if(mode=="--mock") {
            require(argc==4,"mock arguments"); const fs::path out=fs::absolute(argv[2]);campaign_a::new_directory(out);
            campaign_a::Ledger ledger(out/"mock_budget.jsonl","OFFLINE_MOCK",campaign_a::kSpecSha256,"NO_AUTHORITY");
            campaign_a::Mock io;io.scenario=argv[3];std::string error;
            try { campaign_a::acquire(io,ledger); } catch(const std::exception& e) { error=e.what(); }
            Json receipt;receipt.put("actual_TX",0);receipt.put("hardware_accessed",false);receipt.put("error",error);
            receipt.put("simulated_reservations",ledger.attempts());Json calls;
            for(const auto& x:io.calls){Json v;v.put("",x);calls.push_back({"",v});}receipt.add_child("calls",calls);
            campaign_a::exclusive_text(out/"MOCK_RESULT.json",campaign_a::json_text(receipt));return error.empty()?0:2;
        }
        if(mode=="--offline-boot-check") {
            require(argc==4,"use --offline-boot-check PLAN SESSION; NO_BOARD");
            campaign_a::verify_local();const auto p=plan(argv[2]);
            const auto spec=campaign_a::read_json(campaign_a::kSpecPath);
            campaign_a::check_hash(argv[2],spec.get<std::string>("chunk_plan_sha256."+std::to_string(p.get<int>("chunk_index"))));
            const auto s=campaign_a::read_json(argv[3]);
            require(s.get<std::string>("boot_sha256")==validated_boot(p),"SESSION_BOOT_MISMATCH");
            std::cout << "COMPILED_BOOT_BINDING_PASS_NO_BOARD_NO_AUTHORITY\\n";return 0;
        }
        const bool offline=mode=="--offline-layout";
        require((offline && argc==6) || (mode=="--execute-reviewed" && argc==8),"invalid MP4 arguments; no hardware accessed");
        // argv: mode, plan, run directory, binding receipt, [session, binary SHA,] run ID.
        const auto p=plan(argv[2]);
        const std::string run_id=offline?argv[5]:argv[7];
        require(valid_run_id(run_id),"invalid run ID; no hardware accessed");
        auto host=campaign_a::verify_local();
        for(const std::string key:{"application_plan","measured_waveform","measured_text","expected_tb","priming_waveform"})
            campaign_a::check_hash(p.get<std::string>(key+".path"),p.get<std::string>(key+".sha256"));
        const auto spec=campaign_a::read_json(campaign_a::kSpecPath);
        const int chunk=p.get<int>("chunk_index");
        const int count=spec.get<int>("total_chunks");
        require(count>=1 && count<=256 && chunk>=0 && chunk<count && p.get<int>("total_chunks")==count,"chunk index/count outside pinned finite plan");
        require(p.get<std::string>("application_plan.sha256")==spec.get<std::string>("application_plan.sha256"),"application plan binding mismatch");
        campaign_a::check_hash(argv[2],spec.get<std::string>("chunk_plan_sha256."+std::to_string(chunk)));
        host.put("provenance.tx.path",p.get<std::string>("measured_text.path"));
        host.put("provenance.tx.sha256",p.get<std::string>("measured_text.sha256"));
        auto cfg=config(host,run_id,argc,argv);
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
                acquisition.get<std::string>("spec.sha256")==campaign_a::kSpecSha256 &&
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
        campaign_a::Ledger ledger(out/"engine/budget.jsonl",run_id,campaign_a::kSpecSha256,authority_sha);
        std::ofstream log(record.log_path); require(log.is_open(),"run log unavailable");
        std::string error; record.capture_status="running";
        low_time::start(p.get<std::string>("priming_waveform.sha256").c_str(),p.get<std::string>("measured_waveform.sha256").c_str());
        ApplicationHardware io(cfg,record,log,p);
        try { campaign_a::acquire(io,ledger); record.capture_status="complete"; }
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
#endif

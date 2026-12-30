// HELIX P3 continuous session (P0, Host only). P3 BOOT 867e2b05 is not modified.
//
// Reuses the 11/11 P3 live acquisition unchanged where it touches the board:
//   - campaign_a::Hardware::preflight   (helix ctor/initPlatform, configure_platform,
//     RFDC/PL/LDPC readbacks, load_SSB + LBM readback, stale-queue drain, snapshots)
//   - campaign_a::Hardware::transmit / receive_and_preserve  (same library calls)
//   - TxFragmentationCompletionBarrier for the priming 0->1 barrier
//   - the P3 Guard (generated continuous variant: counters read modulo 16)
// Only the loop changes: one initialization, then TX/RX per grid until the
// bounded session ends. Deviations are policy fields recorded in the receipt.
#define MP4_NO_MAIN
#include "/home/lab609/HELIX_Project_My_Develope/research/HELIX_E1_ATTENUATION_ENTRY_20261108_001/acquisition_001/source/mp4_runner.cpp"
#include "p3_continuous_guard.hpp"
#include <dlfcn.h>
#include <sys/file.h>
#include <openssl/evp.h>

namespace p3c {
using campaign_a::require;
using campaign_a::Json;
namespace fs = std::filesystem;
using Guard = helix_isac_p3_continuous::Guard;

// ---- verbatim from research/HELIX_P3_LIVE_ENTRY_TIMING_20261111_001/source/p3_main.cpp ----
constexpr const char* entry_spec_path="/home/lab609/HELIX_Project_My_Develope/research/HELIX_P3_LIVE_ENTRY_TIMING_20261111_001/p3/acquisition_001/RUNNER_SPEC.json";
constexpr const char* entry_spec_sha="f50c1d0ca8e5697549ea24b415834be99fca37f4f54a64d5110afcb202e7cdd4";
std::string entry_boot(const Json& p) {
    using namespace bracketed;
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
    using namespace bracketed;
    const Json p=campaign_a::read_json(path);
    require(p.get<std::string>("rx_split")=="SPLIT7_2x", "HARNESS_SPLIT_CONTRACT_ERROR");
    require(p.get<std::string>("task_id")==kApplicationTaskId &&
            p.get<std::string>("case_id")=="MP4_RX72_CHUNK" &&
            p.get<std::string>("boot_sha256")==entry_boot(p), "P3 plan identity mismatch");
    require(p.get<int>("profile.rf_mhz")==4900 && p.get<int>("profile.attenuation_db")==10 &&
            p.get<std::string>("profile.bw")=="BW_MODE_LOW" && p.get<int>("profile.scs_khz")==30 &&
            p.get<int>("profile.n_re")==145 && p.get<std::string>("profile.modulation")=="QPSK" &&
            p.get<int>("profile.rate_x1024")==490 && p.get<int>("profile.ssb_sync")==10392 &&
            p.get<std::string>("profile.tx_split")=="SPLIT7_2x", "canonical profile mismatch");
    require(p.get<std::string>("host_application_profile.profile_id")=="HELIX_RX72X_QPSK_BASELINE_V1" &&
            p.get<int>("host_application_profile.tbs_bytes")==2688 &&
            p.get<int>("host_application_profile.code_blocks")==3,
            "explicit sealed QPSK Host application profile required");
    campaign_a::check_hash(p.get<std::string>("host_application_profile.profile_contract.path"),
                          p.get<std::string>("host_application_profile.profile_contract.sha256"));
    return p;
}
// ---- end verbatim block (budget/E1/observer checks belong to the one-chunk campaign) ----

#include "p3_boot_profiles.hpp"

static bool has_burst_drain(const std::string& sha) {
    return qualified_image("P3PD", sha) || qualified_image("P3PDU", sha) || qualified_image("P3PDUA", sha) ||
           qualified_image("P3PDUA_A2", sha);
}
constexpr const char* kP3Boot="867e2b05b92118efc8bca96a351a74ff835b2c5ee69c0ad373a0cfb6fec29a28";
constexpr double kRfAirtimeUsPerGrid=123776.0/245.76; // DAC beats per grid / RF AXIS clock (computed)

int64_t mono(){return std::chrono::duration_cast<std::chrono::nanoseconds>(
    std::chrono::steady_clock::now().time_since_epoch()).count();}
std::string sha_bytes(const void* data,size_t n){
    unsigned char out[EVP_MAX_MD_SIZE];unsigned len=0;
    require(EVP_Digest(data,n,out,&len,EVP_sha256(),nullptr)==1,"SHA256_FAILED");
    std::ostringstream s;for(unsigned i=0;i<len;++i)s<<std::hex<<std::setw(2)<<std::setfill('0')<<unsigned(out[i]);
    return s.str();
}
std::vector<int16_t> read_waveform(const Json& d){
    const fs::path path=d.get<std::string>("path");
    require(path.is_absolute()&&!fs::is_symlink(path)&&fs::is_regular_file(path)&&fs::file_size(path)==97440&&
            d.get<size_t>("size_bytes")==97440,"WAVEFORM_DESCRIPTOR_REJECTED");
    std::vector<int16_t> v(48720);std::ifstream in(path,std::ios::binary);
    in.read(reinterpret_cast<char*>(v.data()),97440);require(in.good(),"WAVEFORM_READ_FAILED");
    require(sha_bytes(v.data(),97440)==d.get<std::string>("sha256"),"WAVEFORM_SHA_REJECTED");
    return v;
}
Json descriptor(const fs::path& path){
    std::ifstream in(path,std::ios::binary);std::vector<char> b((std::istreambuf_iterator<char>(in)),{});
    Json d;d.put("path",path.string());d.put("size_bytes",b.size());d.put("sha256",sha_bytes(b.data(),b.size()));return d;
}

struct Session {
    fs::path config_path,root,run;Json config;std::string mode,run_id,config_sha;
    std::string session_boot=kP3Boot;
    bool burst_drain=false, tdm=false;
    std::vector<std::string> packed_raw_sha;
    unsigned sense_max=0, comm_max=0, sense_n=0, senses=0, comms=0, rf_grids=0, last_copies=0;
    std::string tdm_end;
    // OTA demo: tolerate empty bursts up to empty_max consecutive (0: original NO_IQ_OR_WINDOWS fault).
    unsigned empty_max=0, empty_run=0; Json empty_list; bool empty_stop=false;
    // Joint V1: role JOINT (one camera grid replayed sense_n times), only with config joint.
    bool joint=false; unsigned joints=0; std::string current_role;
    // demo_prep_007: durability.mode SESSION_END skips the fsync of raw/iq.bin, WINDOWS.json and
    // Grid.index.json of SENSE/JOINT bursts; the Host syncs the filesystem once at session end.
    bool defer_data=false; unsigned long deferred_iq=0, deferred_windows=0, deferred_index=0;
    fs::path pending_comm;
    #include "lease.inc"
    std::optional<uint64_t> previous_burst_tick;
    bool room_for_rf() {
        if(!stop_requested() && deadline-mono()>int64_t(copies*kRfAirtimeUsPerGrid*1000)) return true;
        requested_stop=true;
        tdm_end=(campaign_a::interrupted || fs::exists(run/"STOP_REQUEST.json")) ? "OPERATOR_STOP" : "SECONDS_LIMIT";
        return false;
    }

    unsigned rd_bursts=0, bursts_finished=0;
    std::optional<uint32_t> last_burst_seq;
    std::string priming_policy;bool rx_flush=false,fragmenter_wait=false;
    int64_t started=mono(),deadline=0;unsigned max_grids=0,credit_window=0,credit_timeout_ms=0,job_timeout_ms=0;
    bool runtime_jobs=false,input_ended=false,requested_stop=false,rx_enabled=false;
    std::vector<Json> static_inputs;unsigned repeat=1, copies=0;
    std::string first_error,cleanup_error,last_transaction_sha;std::vector<std::string> raw_sha;
    unsigned completed=0,tx_reservations=0,trigger_tx=0,trigger_rx=0,primings=0,admitted=0,credits=0;
    int board_lock=-1;Json stats;

    explicit Session(const fs::path& path,const std::string& cli_mode):config_path(fs::canonical(path)){
        boost::property_tree::read_json(config_path.string(),config);
        {std::ifstream in(config_path,std::ios::binary);std::vector<char> b((std::istreambuf_iterator<char>(in)),{});
         require(!b.empty()&&b.size()<=1024*1024,"CONFIG_SIZE");config_sha=sha_bytes(b.data(),b.size());}
        require(config.get<std::string>("schema")=="P3_DEMO_NATIVE_V3","CONFIG_SCHEMA");
        mode=config.get<std::string>("mode");
        require((cli_mode=="--physical"&&(mode=="PHYSICAL_OTA"||mode=="PHYSICAL_CONDUCTED"))||(cli_mode=="--offline-shim"&&mode=="OFFLINE_SHIM"),
            "CLI_MODE_CONFIG_MISMATCH");
        if(mode!="OFFLINE_SHIM")
            require(std::getenv("LD_PRELOAD")==nullptr && !dlsym(RTLD_DEFAULT,"helix_p3_offline_shim_active"),
                "PHYSICAL_MODE_REFUSES_PRELOAD_OR_SHIM");
        else {
            auto active=reinterpret_cast<int(*)()>(dlsym(RTLD_DEFAULT,"helix_p3_offline_shim_active"));
            require(active&&active()==1,"OFFLINE_MODE_REQUIRES_LOADED_SHIM_NO_BOARD_TRAFFIC");
        }
        run_id=config.get<std::string>("run_id");
        require(bracketed::valid_run_id(run_id),"RUN_ID_REJECTED");
        const auto seconds=config.get<int>("max_seconds");max_grids=config.get<unsigned>("max_grids");
        require(seconds>=1&&seconds<=900&&max_grids>=1&&max_grids<=100000,"SESSION_BOUNDS_REJECTED");
        deadline=started+int64_t(seconds)*1000000000;
        priming_policy=config.get<std::string>("policy.priming");
        copies=config.get<unsigned>("replay_copies",0);
        burst_drain=config.get<bool>("burst_drain",false);
        rd_bursts=config.get<unsigned>("rd_bursts",0);
        require(!rd_bursts || (rd_bursts<=6250 && copies==16 && burst_drain && max_grids==16*rd_bursts),
                "RD_BURST_BUDGET");
        tdm=bool(config.get_child_optional("tdm"));
        require(tdm && config.get<unsigned>("extension_seconds")>=1 && config.get<unsigned>("extension_seconds")<=300,"V3_GRANT_REQUIRED");
        if(config.get_child_optional("ota_demo")) {
            require(config.get<std::string>("ota_demo.schema")=="P3_OTA_DEMO_V1","OTA_DEMO_SCHEMA");
            empty_max=config.get<unsigned>("ota_demo.empty_burst_max_consecutive");
            require(empty_max>=1 && empty_max<=1000,"OTA_DEMO_EMPTY_LIMIT");
        }
        if(config.get_child_optional("joint")) {
            require(config.get<std::string>("joint.schema")=="P3_JOINT_V1","JOINT_SCHEMA");
            joint=true;
        }
        if(config.get_child_optional("durability")) {
            const auto durability=config.get<std::string>("durability.mode");
            require(durability=="STRICT"||durability=="SESSION_END","DURABILITY_MODE");
            defer_data=durability=="SESSION_END";
        }
        if (tdm) {
            sense_max=config.get<unsigned>("tdm.sensing_bursts");
            comm_max=config.get<unsigned>("tdm.communication_tbs");
            sense_n=config.get<unsigned>("tdm.sensing_copies");
            require(sense_max>=1 && sense_max<=6250 && comm_max>=1 && comm_max<=1024 &&
                    (sense_n==16 || sense_n==64) && config.get<unsigned>("tdm.communication_copies")==2 &&
                    max_grids==config.get<unsigned>("tdm.total_grids") && max_grids>=2 &&
                    seconds==config.get<int>("tdm.seconds") && copies==sense_n && !rd_bursts && burst_drain,"TDM_LIMITS");
            const auto end=config.get<int64_t>("tdm_deadline_ns");
            require(end>mono() && end<=deadline,"TDM_SESSION_TIME_BOUND");
            require(sense_max==unsigned(seconds) && comm_max==unsigned(seconds) && max_grids==(sense_n+2)*unsigned(seconds),"V3_TIME_AND_ROLE_BOUNDS");
            deadline=end;
        }
        if (burst_drain) {
            for (const char* key : {"drain_status","drain_sent","drain_timeout"}) stats.put(key,"UNKNOWN");
            stats.put("drain_status_valid",false);
            stats.put("drain_received",0); stats.put("drain_raw_grids",0);
        }
        require(!burst_drain || copies,"DRAIN_NEEDS_REPLAY");
        require(copies ? priming_policy=="NO_PRIMING_BURST" : (priming_policy=="SESSION_ONCE"||priming_policy=="PER_GRID"),"PRIMING_POLICY");
        rx_flush=config.get<bool>("policy.rx_flush_per_grid");fragmenter_wait=config.get<bool>("policy.fragmenter_wait_per_grid");
        const auto kind=config.get<std::string>("input.kind");
        if(kind=="STATIC"){
            for(const auto& x:config.get_child("input.waveforms"))static_inputs.push_back(x.second);
            repeat=config.get<unsigned>("input.repeat",1);
            require(!static_inputs.empty()&&repeat>=1&&static_inputs.size()*repeat<=max_grids,"STATIC_INPUT_BOUNDS");
        }else{
            require(kind=="RUNTIME_JOBS","INPUT_KIND");runtime_jobs=true;
            job_timeout_ms=config.get<unsigned>("input.timeout_ms");require(job_timeout_ms>=100&&job_timeout_ms<=600000,"JOB_TIMEOUT_BOUNDS");
        }
        if(copies) require(copies>=2 && copies<=256 && (tdm || rd_bursts || copies==max_grids) && !runtime_jobs &&
                          static_inputs.size()==1 && repeat==1,"REPLAY_INPUT_BUDGET");
        if(tdm) require(static_inputs.at(0).get<std::string>("sha256")==
            "1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2","TDM_FIXED_SENSING_X");
        if(config.get_child_optional("credits")){
            credit_window=config.get<unsigned>("credits.window");credit_timeout_ms=config.get<unsigned>("credits.timeout_ms");
            require(credit_window>=1&&credit_window<=4&&credit_timeout_ms>=100&&credit_timeout_ms<=600000,"CREDIT_BOUNDS");
        }
        run=config_path.parent_path();root=run/"p3_run";campaign_a::new_directory(root);
        previous_grant=config_sha;
        if(mode!="OFFLINE_SHIM")authorize();
        // Loopback only: a rehearsal config may pin an authorization record; only its joint binding is checked.
        else if(config.get_child_optional("authorization")){
            const fs::path shim_auth=config.get<std::string>("authorization.path");
            campaign_a::check_hash(shim_auth,config.get<std::string>("authorization.sha256"));
            joint_authorization(campaign_a::read_json(shim_auth));
        }
    }
    // Joint V1: RF_AUTH records P3_JOINT_V1 exactly when this config carries joint, with the same grant.
    void joint_authorization(const Json& a){
        const bool granted=bool(a.get_child_optional("joint"));
        require(granted==joint,"JOINT_AUTH_MISMATCH");
        if(joint) require(a.get<std::string>("joint.schema")==config.get<std::string>("joint.schema") &&
                          a.get<unsigned>("joint.tbs_per_burst")==1 && a.get<unsigned>("joint.replays")==sense_n,
                          "JOINT_AUTH_MISMATCH");
    }
    void authorize(){
        const fs::path auth_path=config.get<std::string>("authorization.path");
        campaign_a::check_hash(auth_path,config.get<std::string>("authorization.sha256"));
        const auto a=campaign_a::read_json(auth_path);
        joint_authorization(a);
        session_boot=a.get<std::string>("boot_sha256");
        const bool original=session_boot==kP3Boot;
        const bool drain_image=has_burst_drain(session_boot);
        require(burst_drain==(copies && drain_image),"DRAIN_IMAGE_MODE_MISMATCH");
        if (tdm) {
            require(a.get<bool>("confirmations.terminal_renewal") && a.get<unsigned>("extension_seconds")==config.get<unsigned>("extension_seconds") && a.get<int64_t>("deadline_ns")==deadline,"INITIAL_AUTH_DEADLINE");
            require((qualified_image("P3PDU",session_boot) || qualified_image("P3PDUA",session_boot) ||
                     qualified_image("P3PDUA_A2",session_boot)) &&
                    a.get<bool>("confirmations.finite_replay") && config.get<std::string>("session_id")==a.get<std::string>("session_id") &&
                    config.get<std::string>("boot_sha256")==session_boot && a.get<int>("max_seconds")==config.get<int>("max_seconds") &&
                    a.get<unsigned>("max_grids")==max_grids && a.get<unsigned>("rd_bursts")==0 &&
                    a.get<unsigned>("replay_copies")==0, "TDM_AUTH_IDENTITY");
            for(const char* field: {"sensing_bursts","communication_tbs","total_grids","seconds","sensing_copies","communication_copies"}) {
                const std::string key=std::string("tdm.")+field;
                require(config.get<unsigned>(key)==a.get<unsigned>(key),"TDM_AUTH_LIMITS");
            }
        } else require(a.get<unsigned>("rd_bursts",0)==rd_bursts &&
                (!rd_bursts || (drain_image && a.get<unsigned>("max_grids")==max_grids)) &&
                a.get<unsigned>("replay_copies",0)==copies &&
                (!copies || ((qualified_image("P3P",session_boot) || drain_image) && a.get<bool>("confirmations.finite_replay"))), "REPLAY_REQUIRES_EXACT_P3P_AUTHORIZATION");
        if(!original){
            const auto k1_path=a.get<std::string>("card_readback.path");
            campaign_a::check_hash(k1_path,a.get<std::string>("card_readback.sha256"));
            const auto k1=campaign_a::read_json(k1_path);
            require(qualified_image(k1.get<std::string>("image"),session_boot)
                    &&k1.get<std::string>("boot_sha256")==session_boot&&k1.get<std::string>("status")=="PASS"
                    &&k1.get<std::string>("uuid")=="15FA-1B2F"&&k1.get<std::string>("method")=="O_DIRECT"
                    &&k1.get<std::string>("action")=="put"&&k1.get<unsigned>("verified_files")==12,"P3_K1_MISMATCH");
        }
        require(a.get<bool>(original?"confirmations.original_card_867e2b05_confirmed":"confirmations.k1_card_confirmed"),
                "P3_CARD_CONFIRMATION");
        require(a.get<std::string>("schema")== (tdm ? "P3_TDM_RF_AUTH_V3" : "HELIX_P3_RF_AUTHORIZATION_V1")&&a.get<bool>("rf_authorized")&&
                (mode=="PHYSICAL_OTA" ? (
                a.get<std::string>("rf_environment")=="OTA"&&
                a.get<bool>("confirmations.ota_wiring_same_boot")&&
                a.get<std::string>("boot_gate.sha256")==config.get<std::string>("boot_gate.sha256")&&
                a.get<int>("external_attenuation_db")==0&&a.get<bool>("antenna_or_amplifier_connected")&&!a.get<bool>("external_amplifier")
                ) : (
                a.get<std::string>("rf_environment")=="CONDUCTED"&&
                a.get<int>("total_attenuation_db")==10&&!a.get<bool>("antenna_or_amplifier_connected")
                ))&&
                a.get<int>("max_seconds")>=config.get<int>("max_seconds")&&a.get<unsigned>("max_grids")>=max_grids&&
                a.get<std::string>("run_id")==run_id,"RF_AUTHORIZATION_MISMATCH");
        for(const std::string k:{"board_exclusive","uart_logger_running",
                                 "packet_capture_running","udp_ports_free","operator_present_for_rf_stop"})
            require(a.get<bool>("confirmations."+k),"OPERATOR_CONFIRMATION_MISSING:"+k);
        const auto session_id=a.get<std::string>("session_id");
        require(session_id.size()>=6&&session_id.find("EXAMPLE")==std::string::npos&&session_id.find("PENDING")==std::string::npos,
            "SESSION_NOT_ATTESTED");
        // Single use: the authorization is consumed before any board access.
        campaign_a::exclusive_text(fs::path(auth_path.string()+".consumed"),config_sha+"\n");
        Json claim;claim.put("authorization_sha256",config.get<std::string>("authorization.sha256"));
        claim.put("config_sha256",config_sha);claim.put("session_id",session_id);claim.put("run_id",run_id);
        campaign_a::exclusive_text(root/"AUTHORIZATION_CLAIM.json",campaign_a::json_text(claim));
        const fs::path lock=fs::path(std::string(PROJECT_RESULTS))/"P3_BOARD.lock";
        board_lock=::open(lock.c_str(),O_CREAT|O_RDWR|O_CLOEXEC,0600);
        require(board_lock>=0&&::flock(board_lock,LOCK_EX|LOCK_NB)==0,"P3_BOARD_LOCK_BUSY");
        require(::geteuid()!=0,"RUN_AS_OPERATOR_NOT_ROOT");
    }
    bool stop_requested(){
        if(!campaign_a::interrupted && !fs::exists(run/"STOP_REQUEST.json")) renew_if_available();
        if(campaign_a::interrupted||fs::exists(run/"STOP_REQUEST.json")||mono()>=deadline){requested_stop=true;return true;}
        return false;
    }
    // ---- runtime job / credit files: same protocol as the loopback native session ----
    bool await_job(unsigned index,std::vector<int16_t>& wave,Json& txn){
        const auto job=run/("TX_"+std::to_string(index)+".json"),ending=run/"TX_END.json";
        const auto end=mono()+int64_t(job_timeout_ms)*1000000;
        while(true){
            if(stop_requested())return false;
            if(fs::exists(ending)){
                const auto e=campaign_a::read_json(ending);
                require(e.get<std::string>("schema")=="HELIX_NATIVE_TX_END_V1"&&e.get<std::string>("config_sha256")==config_sha,"END_IDENTITY");
                if(e.get<unsigned>("count")==index){
                    require(!fs::exists(job)&&e.get<std::string>("last_transaction_sha256")==last_transaction_sha,"END_CONFLICT");
                    input_ended=true;return false;
                }
            }
            if(fs::exists(job))break;
            require(mono()<end,"RUNTIME_JOB_TIMEOUT_NO_RETRY");std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        require(index<max_grids&&!fs::is_symlink(job)&&fs::file_size(job)<=16384,"JOB_PATH");
        const auto j=campaign_a::read_json(job);
        require(j.get<std::string>("schema")=="HELIX_NATIVE_TX_JOB_V1"&&j.get<unsigned>("ordinal")==index&&
                j.get<std::string>("config_sha256")==config_sha,"JOB_IDENTITY");
        txn=j.get_child("transaction");
        require(fs::path(txn.get<std::string>("path"))==run/"transactions"/("TRANSACTION_"+std::to_string(index)+".json"),"TXN_PATH");
        campaign_a::check_hash(txn.get<std::string>("path"),txn.get<std::string>("sha256"));
        const auto t=campaign_a::read_json(txn.get<std::string>("path"));
        require(t.get<unsigned>("ordinal")==index&&t.get<std::string>("config_sha256")==config_sha&&
                t.get<std::string>("previous_transaction_sha256")==last_transaction_sha,"TXN_CHAIN");
        wave=read_waveform(t.get_child("transaction.tx_waveform"));
        last_transaction_sha=txn.get<std::string>("sha256");++admitted;return true;
    }
    void await_credit(unsigned ordinal){
        const auto path=run/("CREDIT_"+std::to_string(ordinal)+".json");
        const auto end=mono()+int64_t(credit_timeout_ms)*1000000;
        while(!fs::exists(path)){
            require(!stop_requested(),"SESSION_STOP_REQUESTED");require(mono()<end,"CREDIT_TIMEOUT_NO_RETRY");
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        const auto c=campaign_a::read_json(path);
        require(c.get<std::string>("schema")=="HELIX_NATIVE_CREDIT_V1"&&c.get<unsigned>("ordinal")==ordinal&&
                c.get<std::string>("config_sha256")==config_sha&&c.get<std::string>("raw_sha256")==raw_sha.at(ordinal),"CREDIT_IDENTITY");
        ++credits;
    }
};

uint32_t read_sm(campaign_a::Hardware& hw){return hw.radio->control->read_register(STREAM_MANAGER_ADDR+CONTROL_REG_OFFSET);}

// Per-grid fragmenter evidence. bit0 is cleared by the TX trigger edge and set on
// transfer completion; a previous grid leaves it at 1, so 0 is not required here.
Json wait_fragmenter(campaign_a::Hardware& hw,int64_t& done_ns){
    Json out;const auto start=mono();int64_t backoff=campaign_a::kInitialPollBackoffUs;unsigned reads=0;uint32_t raw=0;
    while(true){
        const auto before=(mono()-start)/1000;require(before<campaign_a::kCompletionDeadlineUs,"FRAGMENTER_DEADLINE");
        raw=read_sm(hw);++reads;const auto elapsed=(mono()-start)/1000;
        require(elapsed<=campaign_a::kCompletionDeadlineUs,"FRAGMENTER_LATE_READ");
        if(raw&campaign_a::kTxFragmentationCompletionMask)break;
        std::this_thread::sleep_for(std::chrono::microseconds(std::min(backoff,campaign_a::kCompletionDeadlineUs-elapsed)));
        backoff=std::min(backoff*2,campaign_a::kMaximumPollBackoffUs);
    }
    done_ns=mono();out.put("raw",raw);out.put("reads",reads);out.put("elapsed_us",(done_ns-start)/1000);return out;
}
#include "tdm_files.hpp"
void stage_text(const fs::path&,const std::string&);
#include "drain.hpp"
#include "burst.hpp"
#include "tdm_session.hpp"
} // namespace p3c

int main(int argc,char** argv){
    using namespace p3c;
    std::signal(SIGINT,campaign_a::stop_signal);std::signal(SIGTERM,campaign_a::stop_signal);
    std::unique_ptr<Session> s;
    try {
        require(argc==3&&(std::string(argv[1])=="--physical"||std::string(argv[1])=="--offline-shim"),
            "use --physical CONFIG | --offline-shim CONFIG");
        s=std::make_unique<Session>(argv[2],argv[1]);
        require(s->tdm && s->burst_drain,"PACKED_HOST_REQUIRES_MIXED_DRAIN");
    }catch(const std::exception& e){std::cerr<<"P3C_STOP_BEFORE_BOARD: "<<e.what()<<'\n';return 1;}
    Session& S=*s;
    // cfg/record outlive hw: campaign_a::Hardware keeps references to both.
    std::unique_ptr<RunnerConfig> cfg_owner;std::unique_ptr<RunRecord> record_owner;std::ofstream log;
    std::unique_ptr<campaign_a::Hardware> hw;std::unique_ptr<Guard> guard;
    std::vector<Json> status_samples;
    auto now_us=[](){return mono()/1000;};
    try {
        auto host=campaign_a::verify_local();
        const auto p=entry_plan(S.config.get<std::string>("plan.path"));
        campaign_a::check_hash(S.config.get<std::string>("plan.path"),S.config.get<std::string>("plan.sha256"));
        host.put("provenance.tx.path",p.get<std::string>("measured_text.path"));
        host.put("provenance.tx.sha256",p.get<std::string>("measured_text.sha256"));
        cfg_owner=std::make_unique<RunnerConfig>(bracketed::config(host,S.run_id,argc,argv));auto& cfg=*cfg_owner;
        require(entry_boot(p)==kP3Boot,"P3_BASELINE_PLAN");
        cfg.boot_image_sha256=S.session_boot;
        cfg.network_interface=p.get<std::string>("network_interface");require(cfg.network_interface=="enp2s0","FIXED_NIC");
        cfg.dry_run=false;cfg.run_note="P3 continuous session P0; "+S.config.get<std::string>("mode");
        campaign_a::new_directory(S.root/"engine");
        record_owner=std::make_unique<RunRecord>(campaign_a::make_record(cfg,host,S.root/"engine"));auto& record=*record_owner;
        record.rx_bytes_per_packet=97440;
        log.open(record.log_path);require(log.is_open(),"run log unavailable");
        const auto priming=bracketed::ApplicationHardware::binary(p.get<std::string>("priming_waveform.path"));
        campaign_a::check_hash(p.get<std::string>("priming_waveform.path"),p.get<std::string>("priming_waveform.sha256"));
        low_time::start(p.get<std::string>("priming_waveform.sha256").c_str(),"P3_CONTINUOUS");
        hw=std::make_unique<campaign_a::Hardware>(cfg,record,log);
        // Same software-profile gate as the 11/11 adapter, before any board access.
        require(cfg.tx_split==4 && cfg.rx_split==4 && cfg.mod_order==2 && cfg.n_re==145 &&
                cfg.code_rate_x1024==490 && cfg.bandwidth_mode==1 && cfg.rf_center_mhz==4900 && priming.size()==48720,
                "P3_UNSUPPORTED_SOFTWARE_PROFILE");
        const auto t_pre=mono();
        if(S.tdm) require(!S.stop_requested(),"SESSION_STOP_REQUESTED");
        hw->preflight();                                   // 11/11 initialization, once
        S.stats.put("preflight_ms",(mono()-t_pre)/1e6);
        auto record_status=[&](const char* phase,uint32_t raw){
            Json r;r.put("phase",phase);r.put("raw",raw);r.put("host_monotonic_ns",mono());status_samples.push_back(r);};
        guard=std::make_unique<Guard>([&](uint32_t a){return hw->radio->control->read_register(a);},
            // Same call as the 11/11 adapter (radio_control_p3.h is pre-included by the build).
            [&](uint32_t a,uint32_t v){require(a==Guard::key_addr,"P3_WRITE_ADDRESS");hw->radio->control->p3_write_arm(v);},
            now_us,[](int64_t us){std::this_thread::sleep_for(std::chrono::microseconds(us));},record_status,
            Guard::Trace{},Guard::Flush{},S.tdm ? S.max_grids : S.max_grids+S.max_grids+1);
        if(S.tdm) require(!S.stop_requested(),"SESSION_STOP_REQUESTED");
        guard->prepare(helix_isac_p3_continuous::Profile{});
        auto prime=[&](){
            hw->tx=priming;
            hw->arm_priming_completion_barrier();          // first priming after init: bit0 must be 0
            guard->before_tx();++S.tx_reservations;++S.trigger_tx;++S.primings;
            hw->transmit(-1);
            hw->wait_priming_completion_barrier();
            guard->wait_output_complete("PRIMING_OUTPUT_COMPLETE_BEFORE_RX_ENABLE");
            hw->completion_barrier=campaign_a::TxFragmentationCompletionBarrier{};
        };
        auto take_samples=[&](){Json a;for(const auto& x:status_samples)a.push_back({"",x});status_samples.clear();return a;};
        if(S.tdm){
            run_tdm(S,*hw,*guard,record,take_samples);
        } else if(S.rd_bursts){
            run_rd_loop(S,*hw,*guard,record);
        } else if(S.copies){
            run_burst(S,*hw,*guard,record,S.root);
        } else {
        if(qualified_image("P3P",S.session_boot) || has_burst_drain(S.session_boot))
            require(hw->radio->control->read_register(0xB000C010)==0 &&
                    hw->radio->control->read_register(0xB000C018)==0,"N0_NONZERO_REPLAY_SETTING");
        prime();hw->enable_rx();S.rx_enabled=true;
        {Json prep;prep.add_child("p3_status_samples",take_samples());prep.put("t.rx_enabled_ns",mono());
         campaign_a::exclusive_text(S.root/"PREPARE_AND_PRIMING.json",campaign_a::json_text(prep));}
        const unsigned limit=S.runtime_jobs?S.max_grids:unsigned(S.static_inputs.size()*S.repeat);
        for(unsigned index=0;index<limit;++index){
            if(S.stop_requested())break;
            Json grid;grid.put("ordinal",index);const auto t0=mono();grid.put("t.loop_start_ns",t0);
            std::vector<int16_t> wave;Json txn;
            if(S.runtime_jobs){if(!S.await_job(index,wave,txn))break;grid.add_child("runtime_transaction",txn);}
            else{const auto& d=S.static_inputs[index%S.static_inputs.size()];wave=read_waveform(d);grid.add_child("tx_waveform",d);}
            grid.put("t.input_ready_ns",mono());
            if(S.credit_window&&index>=S.credit_window)S.await_credit(index-S.credit_window);
            grid.put("t.credit_ready_ns",mono());
            if(S.priming_policy=="PER_GRID"&&index>0){
                hw->disable_rx();S.rx_enabled=false;
                // HARD_RESET_TX is not pulsed between grids, so bit0 stays 1; P3 counters carry identity.
                hw->tx=priming;guard->before_tx();++S.tx_reservations;++S.trigger_tx;++S.primings;hw->transmit(-1);
                int64_t ignored=0;grid.add_child("priming_fragmenter",wait_fragmenter(*hw,ignored));
                guard->wait_output_complete("PER_GRID_PRIMING_OUTPUT_COMPLETE");
                hw->enable_rx();S.rx_enabled=true;grid.put("t.priming_done_ns",mono());
            }else if(S.rx_flush&&index>0){
                const auto a=mono();hw->disable_rx();hw->enable_rx();grid.put("rx_flush_ns",mono()-a);
            }
            grid.put("fragmenter_pre_tx_raw",read_sm(*hw));
            guard->before_tx();++S.tx_reservations;
            hw->tx=wave;grid.put("tx_sha256",sha_bytes(wave.data(),97440));
            grid.put("t.tx_start_ns",mono());++S.trigger_tx;
            hw->transmit(index);
            grid.put("t.tx_sent_ns",mono());
            if(S.fragmenter_wait){int64_t done=0;grid.add_child("fragmenter",wait_fragmenter(*hw,done));grid.put("t.fragmenter_done_ns",done);}
            ++S.trigger_rx;grid.put("t.rx_trigger_ns",mono());
            campaign_a::Capture cap=guard->receive_then_complete([&](){return hw->campaign_a::Hardware::receive_and_preserve(int(index));});
            grid.put("t.output_complete_ns",mono());
            grid.put("t.receive_start_ns",hw->timeline.receive_start_ns);grid.put("t.receive_complete_ns",hw->timeline.receive_complete_ns);
            grid.put("t.lib_tx_start_ns",hw->timeline.tx_start_ns);grid.put("t.lib_tx_complete_ns",hw->timeline.tx_complete_ns);
            grid.put("capture.status",cap.status);grid.put("capture.received_bytes",cap.received_bytes);
            grid.put("capture.counters_clean",cap.counters_clean);grid.put("capture.desynchronized",cap.desynchronized);
            grid.put("capture.complete",campaign_a::complete(cap));grid.put("guard_completed",guard->completed());
            const auto packet=record.raw_dir/("Packet_"+std::to_string(index)+".bin");
            if(campaign_a::complete(cap)){
                std::ifstream in(packet,std::ios::binary);std::vector<char> b((std::istreambuf_iterator<char>(in)),{});
                require(b.size()==97440,"PACKET_FILE_SIZE");const auto sha=sha_bytes(b.data(),b.size());
                grid.put("raw.path",packet.string());grid.put("raw.size_bytes",97440);grid.put("raw.sha256",sha);S.raw_sha.push_back(sha);
            }
            grid.put("rf_airtime_us_computed",kRfAirtimeUsPerGrid);grid.add_child("p3_status_samples",take_samples());
            grid.put("t.saved_ns",mono());
            campaign_a::exclusive_text(S.root/("Grid_"+std::to_string(index)+".json"),campaign_a::json_text(grid));
            require(campaign_a::complete(cap),"RX_INCOMPLETE_STOP_NO_RETRY:"+cap.status);
            ++S.completed;hw->between_packets();
        }
        if(S.runtime_jobs&&!S.requested_stop&&!S.input_ended&&S.completed==S.max_grids){
            std::vector<int16_t> extra;Json t;require(!S.await_job(S.max_grids,extra,t),"RUNTIME_JOB_BUDGET_EXCEEDED");
        }
        }
    }catch(const std::exception& e){
        const auto message=std::string(e.what());
        const bool operator_stop=S.requested_stop && (message=="SESSION_STOP_REQUESTED" ||
                                                      ((S.tdm || S.rd_bursts) && message=="BURST_STOP_OR_DEADLINE"));
        if(!operator_stop) S.first_error=message;
    }
    // RF stop: no further trigger; RX disabled; post observation; sockets closed with hw.
    try{if(hw&&hw->radio){hw->disable_rx();S.rx_enabled=false;}}catch(const std::exception& e){S.cleanup_error=std::string("RX_DISABLE:")+e.what();}
    if(S.copies && hw && hw->radio){
        try{
            hw->radio->control->replay_copies(0);
            const auto until=mono()+100000000;
            while(hw->radio->control->read_register(0xB000C018)!=0)
                require(mono()<until,"REPLAY_RESTORE_ECHO");
            require(hw->radio->control->read_register(0xB000C010)==0,"REPLAY_RESTORE_REQUEST");
        }catch(const std::exception& e){S.cleanup_error+=std::string(" REPLAY_RESTORE:")+e.what();}
    }
    try{if(hw&&hw->radio)hw->observe_after_if_missing();}catch(const std::exception& e){S.cleanup_error+=std::string(" POST_OBSERVE:")+e.what();}
    hw.reset();low_time::stop();(void)low_time::write_csv((S.root/"LOW_TIME_OBSERVER.csv").string());
    try { sync_unpublished_capture(S.pending_comm); }
    catch(const std::exception& e) { S.cleanup_error+=std::string(" COMM_EVIDENCE:")+e.what(); }
    std::string status=!S.first_error.empty()?"FAULT_STOPPED":!S.cleanup_error.empty()?"INTERRUPTED_OR_UNKNOWN":
        S.requested_stop?"STOPPED_BY_REQUEST_OR_BOUND":"COMPLETE";
    if (S.tdm) {
        if (!S.first_error.empty() || !S.cleanup_error.empty()) status="FAULT";
        if(S.tdm_end.empty()) S.tdm_end= S.requested_stop ? (mono()>=S.deadline ? "SECONDS_LIMIT" : "OPERATOR_STOP") : status;
        publish_tdm_usage(S, true);
    } else if (S.rd_bursts) {
        if (!S.first_error.empty() || !S.cleanup_error.empty()) status="FAULT";
        else if (!S.requested_stop && S.completed<S.max_grids) status="PARTIAL";
    } else if (S.burst_drain) {
        if (status!="COMPLETE" || !S.completed) status="FAULT";
        else if (S.completed<S.copies) status="PARTIAL";
    }
    Json r;
    if (S.burst_drain)
        for (const char* key : {"drain_status","drain_status_valid","drain_sent","drain_timeout","drain_received","drain_raw_grids"})
            r.put(key,S.stats.get<std::string>(key));
    r.put("schema","HELIX_P3_CONTINUOUS_RECEIPT_V1");r.put("status",status);r.put("mode",S.mode);r.put("run_id",S.run_id);
    r.put("config_sha256",S.config_sha);r.put("first_error",S.first_error);r.put("cleanup_error",S.cleanup_error);
    r.put("completed_grids",S.completed);r.put("tx_reservations",S.tx_reservations);r.put("trigger_tx_calls",S.trigger_tx);
    r.put("trigger_rx_calls",S.trigger_rx);r.put("primings",S.primings);r.put("runtime_admitted",S.admitted);
    r.put("runtime_input_ended",S.input_ended);r.put("credits_accepted",S.credits);r.put("last_transaction_sha256",S.last_transaction_sha);
    if(S.tdm) {r.add_child("usage",tdm_usage(S,true)); r.put("end_reason",S.tdm_end);}
    if(S.empty_max) {r.put("ota_demo.empty_burst_max_consecutive",S.empty_max);
        r.put("ota_demo.empty_bursts_total",S.empty_list.size()); r.add_child("ota_demo.empty_bursts",S.empty_list);}
    if(S.joint) {r.put("joint.schema","P3_JOINT_V1"); r.put("joint.bursts",S.joints);}
    r.put("durability.schema","P3_NATIVE_DURABILITY_V1"); r.put("durability.mode",S.defer_data?"SESSION_END":"STRICT");
    r.put("durability.deferred_iq_bin",S.deferred_iq); r.put("durability.deferred_windows_json",S.deferred_windows);
    r.put("durability.deferred_grid_index_json",S.deferred_index);
    r.put("durability.deferred_fsync_calls",2*(S.deferred_iq+S.deferred_windows+S.deferred_index));
    r.put("rd_bursts",S.rd_bursts);r.put("bursts_finished",S.bursts_finished);
    r.put("replay_copies",S.copies); r.put("burst_drain",S.burst_drain);
    r.put("initializations",1);r.put("rx_enabled_after",S.rx_enabled);r.put("session_seconds",(mono()-S.started)/1e9);
    r.put("policy.priming",S.priming_policy);r.put("policy.rx_flush_per_grid",S.rx_flush);r.put("policy.fragmenter_wait_per_grid",S.fragmenter_wait);
    r.put("hardware_accessed",S.mode!="OFFLINE_SHIM");r.put("boot_sha256_pinned",S.session_boot);r.put("historical_plan_boot_sha256",kP3Boot);
    r.add_child("stats",S.stats);
    Json samples;for(const auto& x:status_samples)samples.push_back({"",x});r.add_child("p3_status_samples_unflushed",samples);
    r.put("deviations_from_11_11",S.rd_bursts ? "one finite upload per RD map, cumulative DONE32, no priming" : S.copies ? "one finite upload, no priming, separate RX stamp FIFO and DONE32" : "single initialization per session; P3 counters read modulo 16 (no two-TX cap); "
        "status reads staged in memory and saved per grid instead of one fsync per read; E1 first-read status not collected; "
        "optional per-grid RX flush/priming/fragmenter wait per policy");
    try{campaign_a::exclusive_text(S.root/"P3_SESSION_RECEIPT.json",campaign_a::json_text(r));}
    catch(const std::exception& e){std::cerr<<"RECEIPT_WRITE_FAILED: "<<e.what()<<'\n';return 3;}
    return status!="FAULT" && S.first_error.empty() && S.cleanup_error.empty() ? 0 : 2;
}

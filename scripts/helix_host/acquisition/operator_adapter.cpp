// Thin plan binding around byte-identical, reviewed 1+1 acquisition methods.
// No generic runner main, no campaign authorization or previous budget reuse.
#include "frozen_acquisition.hpp"
using namespace campaign_a;

static fs::path pinned(const fs::path& base_path, const Json& value) {
    const fs::path path = fs::absolute(base_path / value.get<std::string>("path"));
    check_hash(path, value.get<std::string>("sha256"));
    return path;
}
static std::vector<int16_t> read_binary(const fs::path& path) {
    require(fs::file_size(path) == 97440, "baseline waveform size mismatch");
    std::ifstream input(path, std::ios::binary);
    std::vector<int16_t> result(48720);
    input.read(reinterpret_cast<char*>(result.data()), 97440);
    require(input.good(), "waveform binary read failed");
    return result;
}
struct PlanHardware : Hardware {
    std::vector<int16_t> measured;
    PlanHardware(RunnerConfig& c, RunRecord& r, std::ofstream& l,
                 const fs::path& priming, const fs::path& data)
        : Hardware(c, r, l), measured(read_binary(data)) { tx = read_binary(priming); }
    void transmit(int index) {
        // Only source-vector selection changes; SDK TX and timing stay unchanged.
        if (index >= 0) tx.swap(measured);
        Hardware::transmit(index);
    }
};
int main(int argc, char** argv) {
    try {
        std::signal(SIGINT, stop_signal); std::signal(SIGTERM, stop_signal);
        require(argc >= 2, "NO ACTION: --mock OUTPUT SCENARIO | --request-json-v1 REQUEST");
        if (std::string(argv[1]) == "--mock") {
            require(argc == 4, "mock arguments");
            const fs::path out = fs::absolute(argv[2]); new_directory(out);
            Ledger ledger(out / "mock_budget.jsonl", "HOST_ONLY_MOCK_NOT_TX", "mock", "no-authority");
            Mock io; io.scenario = argv[3]; std::string error;
            try { acquire(io, ledger); } catch (const std::exception& e) { error=e.what(); }
            std::ostringstream text;
            text << "{\"hardware_accessed\":false,\"actual_tx_reservations\":0,\"simulated_reservations\":"
                 << ledger.attempts() << ",\"mock_capture_complete\":" << (error.empty()?"true":"false")
                 << ",\"error\":" << q(error) << ",\"calls\":[";
            for (size_t i=0;i<io.calls.size();++i) { if(i)text<<',';text<<q(io.calls[i]); }
            text << "]}\n"; exclusive_text(out / "MOCK_RESULT.json",text.str());
            return error.empty()?0:2;
        }
        require(std::string(argv[1]) == "--request-json-v1" && argc == 3, "unknown command; no hardware");
        const fs::path request_path=fs::absolute(argv[2]);const Json request=read_json(request_path);
        require(request.get<std::string>("contract")=="HELIX_ACQUISITION_REQUEST_V1", "request contract");
        const fs::path plan_path=pinned(request_path.parent_path(),request.get_child("plan"));
        const std::string plan_sha=::sha256_file(plan_path);
        const char* broker=std::getenv("HELIX_OPERATOR_GATE_PLAN_SHA");
        require(broker && plan_sha==broker, "must be launched by plan-bound operator broker after prerequisite validation");
        const fs::path approval_path=pinned(request_path.parent_path(),request.get_child("authorization"));
        const Json approval=read_json(approval_path), plan=read_json(plan_path);
        require(approval.get<std::string>("contract")=="HELIX_OPERATOR_AUTHORIZATION_V1" &&
            approval.get<std::string>("operator_intent")=="LIVE_RF_FOR_THIS_PLAN_ONLY" &&
            approval.get<std::string>("plan_sha256")==plan_sha &&
            approval.get<int>("max_tx_reservations")==2, "new explicit two-TX approval required");
        const fs::path session_path=pinned(approval_path.parent_path(),approval.get_child("session"));
        const Json session=read_json(session_path);
        require(session.get<std::string>("session_id")==approval.get<std::string>("session_id"),"session mismatch");
        const Json& phy=plan.get_child("resolved.phy");
        require(phy.get<std::string>("modulation")=="QPSK" && phy.get<int>("n_re")==145 &&
            phy.get<int>("code_rate_x1024")==490 && phy.get<int>("subcarrier_spacing_khz")==30 &&
            phy.get<std::string>("tx_split")=="SPLIT7_2x" && phy.get<std::string>("rx_split")=="SPLIT7_2x" &&
            plan.get<int>("schedule.measured")==1 && plan.get<int>("schedule.priming")==1 &&
            plan.get<int>("resolved.recipe.runtime_ssb_sync")==10392 &&
            plan.get<int>("resolved.rf.center_frequency_mhz")==4900, "adapter supports canonical 1+1 only");
        const fs::path output=fs::absolute(request.get<std::string>("output_directory"));
        const Json claim=read_json(approval_path.string()+".consumed");
        require(claim.get<std::string>("plan_sha256")==plan_sha &&
            fs::path(claim.get<std::string>("run_directory"))==output.parent_path(),"exclusive broker budget claim required");
        const fs::path priming=pinned(plan_path.parent_path(),plan.get_child(Json::path_type("resolved/artifacts/canonical_waveform.bin", '/')));
        fs::path data=priming;
        const auto application=plan.get_child_optional("application.waveforms");
        if(application) { require(application->size()==1,"single measured waveform only"); data=pinned(plan_path.parent_path(),application->front().second); }
        new_directory(output);
        Ledger ledger(output/"budget.jsonl","HELIX_OPERATOR_ONE_PLUS_ONE",plan_sha,::sha256_file(approval_path));
        const fs::path measured_text=output/"measured_tx.txt";
        { std::ofstream text(measured_text);for(auto value:read_binary(data))text<<value<<'\n'; }
        check_hash(host_path,host_sha);Json host=read_json(host_path);
        // Historical host receipt is used only for unchanged baseline configuration artifacts.
        host.put("provenance.tx.path",measured_text.string());host.put("provenance.tx.sha256",::sha256_file(measured_text));
        RunnerConfig cfg=fixed_config(host,argc,argv,1);
        cfg.experiment_name="HELIX_OPERATOR_1PLUS1";cfg.experiment_protocol="HELIX_OPERATOR_PLAN_BOUND_V1";
        cfg.replicate_id="OPERATOR_SINGLE_RUN";cfg.run_note="Plan-bound canonical 1+1; no retry; public PHY reference is not application BER reference";
        cfg.boot_image_sha256=session.get<std::string>("boot_sha256");
        cfg.boot_session_id=session.get<std::string>("session_id");
        cfg.network_interface=session.get<std::string>("network_interface");
        cfg.waveform_catalog_sha256=plan.get<std::string>("resolved.catalog.sha256");
        cfg.dry_run=false;cfg.fresh_boot_confirmed=true;
        RunRecord record=make_record(cfg,host,output);record.manifest_path=output/"manifest.json";
        std::ofstream log(record.log_path);require(log.is_open(),"log unavailable");
        PlanHardware io(cfg,record,log,priming,data);std::string error;
        try { acquire(io,ledger);record.capture_status="complete"; }
        catch(const std::exception& e){error=e.what();record.capture_status="failed";record.error_message=error;}
        record.finished_local=timestamp_string();record.nic_end=capture_nic_snapshot(cfg.network_interface);
        write_manifest(cfg,record);log.flush();fsync_file(record.log_path);
        std::ostringstream receipt;
        receipt<<"{\"request_sha256\":"<<q(::sha256_file(request_path))<<",\"session_id\":"<<q(cfg.boot_session_id)
            <<",\"actual_tx_reservations\":"<<ledger.attempts()<<",\"priming_count\":"<<(ledger.attempts()>0?1:0)
            <<",\"measured_count\":"<<(ledger.attempts()>1?1:0)<<",\"retry_count\":0,\"valid_barrier_0_to_1\":"
            <<(io.completion_barrier.transition_observed()?"true":"false")<<",\"error\":"<<q(error)<<"}\n";
        exclusive_text(output/"ACQUISITION_OUTCOME.json",receipt.str());
        return error.empty()?0:2;
    } catch(const std::exception& error) { std::cerr<<"STOP before further action: "<<error.what()<<'\n';return 2; }
}

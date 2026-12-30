// Called by the native owner. Each extension is usable only in the old grant's last minute.
unsigned lease_number=0;
std::string previous_grant;
void renew_if_available() {
    const auto now=mono();
    if(!tdm || now>=deadline || deadline-now>60000000000LL) return;
    const auto path=run/"authorizations"/("renew_"+std::to_string(lease_number+1)+".json");
    if(!fs::exists(path)) return;
    require(!fs::is_symlink(path) && fs::file_size(path)<8192,"RENEWAL_PATH");
    const Json pin=descriptor(path);
    const auto grant=campaign_a::read_json(path);
    campaign_a::check_hash(path,pin.get<std::string>("sha256"));
    const auto seconds=grant.get<unsigned>("extension_seconds");
    const auto confirmed=grant.get<int64_t>("confirmed_ns");
    require(grant.get<std::string>("schema")=="P3_DEMO_RENEWAL_V3" &&
            grant.get<std::string>("decision")=="yes" && grant.get<std::string>("config_sha256")==config_sha &&
            grant.get<std::string>("run_id")==run_id && grant.get<std::string>("mode")==mode &&
            grant.get<unsigned>("number")==lease_number+1 &&
            grant.get<std::string>("previous_sha256")==previous_grant &&
            confirmed>=deadline-60000000000LL && confirmed<=now &&
            grant.get<int64_t>("previous_deadline_ns")==deadline &&
            seconds==config.get<unsigned>("extension_seconds") && seconds>=1 && seconds<=300 &&
            grant.get<int64_t>("deadline_ns")==deadline+int64_t(seconds)*1000000000 &&
            max_grids<=UINT32_MAX-(sense_n+2)*seconds && mono()<deadline,"RENEWAL_IDENTITY_OR_TIME");
    // One additional SENSE and one COMM budget per authorized second. Never refund charges.
    sense_max+=seconds; comm_max+=seconds; max_grids+=seconds*(sense_n+2);
    deadline+=int64_t(seconds)*1000000000;
    previous_grant=pin.get<std::string>("sha256"); ++lease_number;
    Json ack; ack.add_child("grant",pin); ack.put("deadline_ns",deadline);
    ack.put("used_grids",rf_grids); ack.put("cumulative_reserved_rf_ticks",uint64_t(rf_grids)*123776);
    ack.put("accepted_ns",mono());
    campaign_a::exclusive_text(run/"authorizations"/("accepted_"+std::to_string(lease_number)+".json"),
                               campaign_a::json_text(ack));
}

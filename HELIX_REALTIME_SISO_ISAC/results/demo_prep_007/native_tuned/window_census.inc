// Native IQ carries no window ID. Enumerate the independent FIFO before starting another burst.
Json stamp_list;
auto append_stamp=[&](uint32_t number,uint64_t tick) {
    Json stamp; stamp.put("seq",number); stamp.put("tick",tick);
    stamp_list.push_back({"",stamp});
};
for(const auto& row:drain_rows)
    append_stamp(row.get<uint32_t>("stamp.seq"),row.get<uint64_t>("stamp.tick"));
const bool residual=(read(head)&1)!=0;
while(read(head)&1) {
    active();
    const auto number=read(seq), low=read(lo), high=read(hi);
    const auto tick=(uint64_t(high)<<32)|low;
    append_stamp(number,tick);
    if(stamp_list.size()>s.copies || read(lost)!=0 ||
       (previous && number!=uint32_t(*previous+1)) || (previous_tick && tick<=*previous_tick) ||
       read(seq)!=number) {
        Json observed; observed.add_child("stamps",stamp_list); observed.put("raw_count",count);
        campaign_a::exclusive_text(output/"WINDOW_FAULT.json",campaign_a::json_text(observed));
        throw std::runtime_error("BURST_EXTRA_WINDOW_OR_LOSS");
    }
    pop(); previous=number; previous_tick=tick;
}
const bool empty_burst=stamp_list.empty();
require(!empty_burst || s.empty_max,"NO_IQ_OR_WINDOWS");
if(!empty_burst) {
const auto first_tick=stamp_list.front().second.get<uint64_t>("tick");
std::optional<uint64_t> last_slot;
for(const auto& item:stamp_list) {
    const auto delta=item.second.get<uint64_t>("tick")-first_tick;
    const auto slot=(delta+61888)/123776;
    const auto residual_ticks=int64_t(delta)-int64_t(slot)*123776;
    require(slot<s.copies && (!last_slot || slot>*last_slot) && std::abs(residual_ticks)<=64,
            "WINDOW_IDENTITY_OUTSIDE_REPLAY");
    last_slot=slot;
}
require(!s.previous_burst_tick || first_tick>*s.previous_burst_tick,"STAMP_EPOCH_BETWEEN_BURSTS");
s.previous_burst_tick=previous_tick;
}
if(s.empty_max) {
    s.empty_run=empty_burst ? s.empty_run+1 : 0;
    s.stats.put("ota_demo.empty_burst",empty_burst);
    s.stats.put("ota_demo.consecutive_empty",s.empty_run);
    if(empty_burst) {
        Json e; e.put("burst",prior+1); e.put("role",s.current_role.empty()?(s.pending_comm.empty()?"SENSE":"COMM"):s.current_role);
        e.put("consecutive",s.empty_run); e.put("observed_ns",mono());
        s.empty_list.push_back({"",e});
        if(s.empty_run>=s.empty_max) s.empty_stop=true;
    }
}
Json census;
census.put("schema","P3_WINDOW_CENSUS_V3"); census.put("run_id",s.run_id);
census.put("burst",prior+1); census.put("role",s.current_role.empty()?(s.pending_comm.empty()?"SENSE":"COMM"):s.current_role);
census.put("requested",s.copies); census.put("raw_count",count);
census.put("stamp_count",stamp_list.size()); census.put("missing_iq",stamp_list.size()-count);
census.put("pairing",residual?"AMBIGUOUS_UNTAGGED_IQ":"ORDERED_CANDIDATE");
census.add_child("stamps",stamp_list);
if(s.empty_max) census.put("empty_burst",empty_burst);
if(residual) {
    // A gap can be internal. Neither the first nor the last IQ is provably paired.
    for(auto& row:drain_rows) {row.erase("stamp"); row.put("pairing","UNASSIGNED");}
}
if(s.defer_data && s.pending_comm.empty()) {stage_text(output/"WINDOWS.json",campaign_a::json_text(census)); ++s.deferred_windows;}
else campaign_a::exclusive_text(output/"WINDOWS.json",campaign_a::json_text(census));
s.stats.put("missing_iq",stamp_list.size()-count);
s.stats.put("windows_seen",stamp_list.size());

// Included inside p3c. The legacy data stream contains IQ only; save both
// observations even where the physical mapping can only be an ordered candidate.
void run_burst(Session& s, campaign_a::Hardware& hw, Guard& guard, RunRecord& record, const fs::path& output, const Json* next_wave=nullptr) {
    auto& radio=*hw.radio->control;
    unsigned reads=0, pops=0;
    int64_t read_ns=0, pop_ns=0;
    auto read=[&](uint32_t a){
        const auto t=mono(); const auto word=radio.read_register(a);
        read_ns+=mono()-t; ++reads; return word;
    };
    auto pop=[&](){
        const auto t=mono();radio.pop_rx_stamp();pop_ns+=mono()-t;++pops;
    };
    auto active=[&](){require(!s.stop_requested(),"BURST_STOP_OR_DEADLINE");};
    auto wait_value=[&](uint32_t a,uint32_t value){
        const auto until=mono()+25000000;
        while(read(a)!=value){
            active();require(mono()<until,"REPLAY_SETTING_TIMEOUT");
        }
    };
    constexpr uint32_t req=0xB000C010,done=0xB000C014,echo=0xB000C018;
    constexpr uint32_t head=0xB0009010,seq=0xB0009014,lo=0xB0009018,hi=0xB000901c,lost=0xB0009024;
    const auto baseline=read(done);
    const unsigned prior=s.bursts_finished;
    const unsigned setting=s.tdm ? s.last_copies : (prior ? s.copies : 0);
    require(baseline==(s.tdm ? guard.completed() : prior*s.copies) && read(req)==setting && read(echo)==setting,"BURST_NEEDS_IDLE_TX_BASELINE");
    const auto& tx=next_wave ? *next_wave : s.static_inputs.at(0);
    const auto source_start=mono();
    if (!prior || next_wave) hw.tx=read_waveform(tx);
    s.stats.put("waveform_verified_start_ns",source_start);
    s.stats.put("waveform_verified_end_ns",mono());
    if (!prior) hw.disable_rx();
    unsigned drained=0;
    std::optional<uint32_t> previous;
    if(prior) require(read(head)==0,"WINDOW_BETWEEN_BURSTS");
    while(read(head)&1){
        active();require(drained<257,"STALE_FIFO_DID_NOT_DRAIN");
        auto old=read(seq);
        if(previous) require(old!=*previous,"STALE_FIFO_POP_UNCERTAIN");
        pop(); previous=old; ++drained;
    }
    s.stats.put("stale_stamps_drained",drained);
    s.stats.put("lost_before",read(lost));
    require(s.stats.get<unsigned>("lost_before")==0,"RX_STAMP_LOST_BEFORE_BURST");
    if (!prior || setting!=s.copies) {
        radio.replay_copies(s.copies); wait_value(req,s.copies); wait_value(echo,s.copies);
    }
    guard.reserve_burst(prior,s.copies);
    hw.enable_rx(); s.rx_enabled=true;
    require(read(head)==0,"WINDOW_BEFORE_TX");
    active();
    ++s.tx_reservations; ++s.trigger_tx;
    std::string data_error;
    if (s.burst_drain)
        data_error = collect_board_drain(s, hw, record);
    else
        hw.transmit(0);
    std::optional<uint64_t> previous_tick;
    const auto stamps_start=mono();
    if(prior) previous=s.last_burst_seq;
    const unsigned count = s.burst_drain ? record.received_packets : s.copies;
    std::vector<Json> drain_rows;
    const auto packed_path=record.raw_dir/"iq.bin";
    require(s.packed_raw_sha.size()==count && fs::file_size(packed_path)==97440ull*count,"PACK_SIZE");
    std::ifstream packed(packed_path,std::ios::binary);
    std::vector<char> bytes(97440);
    for(unsigned i=0;i<count;++i){
        active();
        if (!s.burst_drain) {
            ++s.trigger_rx;
            auto capture=hw.receive_and_preserve(i);
            require(campaign_a::complete(capture),"RX_INCOMPLETE:"+capture.status);
        }
        packed.read(bytes.data(),bytes.size());
        require(packed.gcount()==static_cast<std::streamsize>(bytes.size()) &&
                sha_bytes(bytes.data(),bytes.size())==s.packed_raw_sha[i],"PACK_READBACK");
        Json row; row.put("ordinal",i); row.add_child("tx_waveform",tx);
        row.put("raw.offset",uint64_t(i)*bytes.size()); row.put("raw.size_bytes",bytes.size());
        row.put("raw.sha256",s.packed_raw_sha[i]);
        row.put("capture.complete",true);
        row.put("pairing","ORDERED_CANDIDATE");
        const auto until=mono()+25000000;
        while(!(read(head)&1)){
            active();require(read(lost)==0,"RX_STAMP_LOST");require(mono()<until,"RX_STAMP_ABSENT");
        }
        uint32_t number=read(seq),low=read(lo),high=read(hi),loss=read(lost);
        uint64_t tick=(uint64_t(high)<<32)|low;
        row.put("stamp.seq",number);row.put("stamp.tick",tick);row.put("stamp.lost",loss);
        row.put("stamp.tick_hz",245760000);
        auto save_row = [&](){
            campaign_a::exclusive_text(output/("Grid_"+std::to_string(i)+".json"),campaign_a::json_text(row));
        };
        if (s.burst_drain)
            s.stats.put("last_stamp_lost",loss);
        else
            save_row();

        require(loss==0,"RX_STAMP_LOST");
        require(!previous || number==uint32_t(*previous+1),"RX_STAMP_SEQUENCE_GAP");
        require(!previous_tick || tick>*previous_tick,"RX_STAMP_EPOCH_OR_ORDER");
        require(read(seq)==number,"RX_STAMP_UNSTABLE");
        pop();
        if (s.burst_drain) drain_rows.push_back(std::move(row));
        previous=number;previous_tick=tick;
        if (!s.burst_drain) ++s.completed;
    }
    s.stats.put("stamps_and_raw_verify_ms",(mono()-stamps_start)/1e6);
    guard.finish_burst(s.copies,baseline,prior);
    hw.disable_rx(); s.rx_enabled=false;
    s.stats.put("done32_before",baseline);
    s.stats.put("done32_after",read(done));
    s.stats.put("lost_after",read(lost));
    require(data_error.empty(),data_error);
    #include "window_census.inc"
    require(s.stats.get<unsigned>("done32_after")-baseline==s.copies &&
            s.stats.get<unsigned>("lost_after")==0 && read(head)==0,"BURST_EXTRA_WINDOW_OR_LOSS");
    const auto index_start=mono();
    Json rows;
    for(auto& row:drain_rows) rows.push_back({"",std::move(row)});
    Json index;
    index.put("schema","P3_IQ_PACK_V1");
    index.add_child("container",descriptor(packed_path));
    index.add_child("rows",rows);
    const auto idx=output/"Grid.index.json";
    if(s.pending_comm.empty() && !s.defer_data) campaign_a::exclusive_text(idx,campaign_a::json_text(index));
    else {stage_text(idx,campaign_a::json_text(index)); if(s.pending_comm.empty()) ++s.deferred_index;}
    s.stats.put_child("grid_index",descriptor(idx));
    s.stats.put("index_persist_start_ns",index_start);
    s.stats.put("index_persist_end_ns",mono());
    s.completed+=drain_rows.size();
    s.stats.put("burst_csr_reads",reads);s.stats.put("burst_csr_read_ms",read_ns/1e6);
    s.stats.put("stamp_pops",pops);s.stats.put("stamp_pop_command_ms",pop_ns/1e6);
    s.last_burst_seq=previous;
    s.stats.put("pairing",residual?"AMBIGUOUS_UNTAGGED_IQ":"ORDERED_CANDIDATE_NO_INBAND_SEQ");
}

// One hardware session. A rendered product completes each loop iteration.
void run_rd_loop(Session& s, campaign_a::Hardware& hw, Guard& guard, const RunRecord& base) {
    for(unsigned i=0;i<s.rd_bursts && !s.stop_requested();++i) {
        const auto start=mono();
        const auto dir=s.root/("Burst_"+std::to_string(i+1));
        campaign_a::new_directory(dir);
        RunRecord record=base;
        record.raw_dir=dir/"raw"; record.transport_dir=dir/"transport";
        campaign_a::new_directory(record.raw_dir);campaign_a::new_directory(record.transport_dir);
        for(const char* key: {"drain_sent","drain_timeout","drain_status"}) s.stats.put(key,"UNKNOWN");
        s.stats.put("drain_status_valid",false); s.stats.put("drain_received",0);s.stats.put("drain_raw_grids",0);
        run_burst(s,hw,guard,record,dir);
        hw.disable_rx();s.rx_enabled=false;
        ++s.bursts_finished;
        Json result=s.stats;
        result.put("burst",i+1);result.put("start_ns",start);result.put("capture_end_ns",mono());
        result.put("status",record.received_packets==s.copies ? "COMPLETE" : "PARTIAL");
        const auto tmp=dir/"BURST.tmp";
        campaign_a::exclusive_text(tmp,campaign_a::json_text(result));
        fs::rename(tmp,dir/"BURST.json");
        while(!fs::exists(dir/"RD.json")) {
            if(s.stop_requested())return;
            std::this_thread::sleep_for(std::chrono::milliseconds(2));
        }
    }
}

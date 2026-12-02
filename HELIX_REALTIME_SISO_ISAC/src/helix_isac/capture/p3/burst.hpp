// Included inside p3c. The legacy data stream contains IQ only; save both
// observations even where the physical mapping can only be an ordered candidate.
void run_burst(Session& s, campaign_a::Hardware& hw, Guard& guard, RunRecord& record) {
    auto& radio=*hw.radio->control;
    auto read=[&](uint32_t a){return radio.read_register(a);};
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
    require(baseline==0 && read(req)==0 && read(echo)==0,"BURST_NEEDS_IDLE_TX_BASELINE");
    const auto tx=s.static_inputs.at(0);
    hw.tx=read_waveform(tx);
    hw.disable_rx();
    unsigned drained=0;
    std::optional<uint32_t> previous;
    while(read(head)&1){
        active();require(drained<257,"STALE_FIFO_DID_NOT_DRAIN");
        auto old=read(seq);
        if(previous) require(old!=*previous,"STALE_FIFO_POP_UNCERTAIN");
        radio.pop_rx_stamp(); previous=old; ++drained;
    }
    s.stats.put("stale_stamps_drained",drained);
    s.stats.put("lost_before",read(lost));
    require(s.stats.get<unsigned>("lost_before")==0,"RX_STAMP_LOST_BEFORE_BURST");
    radio.replay_copies(s.copies); wait_value(req,s.copies); wait_value(echo,s.copies);
    guard.before_tx();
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
    const unsigned count = s.burst_drain ? record.received_packets : s.copies;
    std::vector<Json> drain_rows;
    for(unsigned i=0;i<count;++i){
        active();
        if (!s.burst_drain) {
            ++s.trigger_rx;
            auto capture=hw.receive_and_preserve(i);
            require(campaign_a::complete(capture),"RX_INCOMPLETE:"+capture.status);
        }
        auto file=record.raw_dir/("Packet_"+std::to_string(i)+".bin");
        require(fs::file_size(file)==97440,"RX_GRID_SIZE");
        Json row; row.put("ordinal",i); row.add_child("raw",descriptor(file)); row.add_child("tx_waveform",tx);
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
            campaign_a::exclusive_text(s.root/("Grid_"+std::to_string(i)+".json"),campaign_a::json_text(row));
        };
        if (s.burst_drain)
            s.stats.put("last_stamp_lost",loss);
        else
            save_row();

        require(loss==0,"RX_STAMP_LOST");
        require(!previous || number==uint32_t(*previous+1),"RX_STAMP_SEQUENCE_GAP");
        require(!previous_tick || tick>*previous_tick,"RX_STAMP_EPOCH_OR_ORDER");
        require(read(seq)==number,"RX_STAMP_UNSTABLE");
        radio.pop_rx_stamp();
        if (s.burst_drain) drain_rows.push_back(std::move(row));
        previous=number;previous_tick=tick;
        if (!s.burst_drain) ++s.completed;
    }
    guard.finish_burst(s.copies,baseline);
    s.stats.put("done32_before",baseline);
    s.stats.put("done32_after",read(done));
    s.stats.put("lost_after",read(lost));
    require(data_error.empty(),data_error);
    require(s.stats.get<unsigned>("done32_after")-baseline==s.copies &&
            s.stats.get<unsigned>("lost_after")==0 && read(head)==0,"BURST_EXTRA_WINDOW_OR_LOSS");
    for (unsigned i=0; i<drain_rows.size(); ++i) {
        campaign_a::exclusive_text(s.root/("Grid_"+std::to_string(i)+".json"),campaign_a::json_text(drain_rows[i]));
        ++s.completed;
    }
    s.stats.put("pairing","ORDERED_CANDIDATE_NO_INBAND_SEQ");
}

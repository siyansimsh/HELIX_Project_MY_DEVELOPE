// Drain owns the control socket from READY through the terminal response.
std::string collect_board_drain(Session& s, campaign_a::Hardware& hw, RunRecord& record) {
    constexpr size_t grid_bytes = 97440;
    struct Observation {
        helix::udp_receive_report transport;
        int64_t start, end;
    };
    std::vector<Observation> observations;
    std::vector<uint8_t> iq(grid_bytes);
    auto& stream = *hw.radio->stream;
    const auto before = capture_nic_snapshot(hw.cfg.network_interface);
    require(before.valid, "DRAIN_NIC_BASELINE");
    hw.timeline.tx_start_ns = mono();
    auto record_status = [&](uint32_t word) {
        s.stats.put("drain_status", word);
        const bool valid = (word & 0xfffe0000u) == 0xd4d00000u;
        s.stats.put("drain_status_valid", valid);
        if (valid) {
            s.stats.put("drain_sent", word & 0xffffu);
            s.stats.put("drain_timeout", bool(word & 0x10000u));
        }
        return valid;
    };
    auto check_airtime = [&](){
        if(s.tdm) require(s.room_for_rf(),"BURST_STOP_OR_DEADLINE");
    };
    check_airtime();
    uint32_t ready = 0;
    require(stream.prepare_burst_drain(grid_bytes, s.copies, ready), "DRAIN_TX_ACK_MISSING");
    s.stats.put("arm_commands_ms",(mono()-hw.timeline.tx_start_ns)/1e6);
    s.stats.put("drain_requests", 1);
    s.stats.put("drain_ready_word", ready);
    if (ready != (0xd4a00000u | s.copies)) {
        if ((ready & 0xfffe0000u) == 0xd4d00000u) record_status(ready);
        throw std::runtime_error("DRAIN_NOT_READY");
    }

    std::string failure;
    unsigned received = 0;
    const auto packed_path=record.raw_dir/"iq.bin";
    require(!fs::exists(packed_path),"PACK_FILE_EXISTS");
    std::ofstream packed(packed_path,std::ios::binary);
    require(packed.good(),"PACK_OPEN");
    s.packed_raw_sha.clear();
    try {
        require(!s.stop_requested(), "BURST_STOP_OR_DEADLINE");
        check_airtime();
        low_time::TransactionScope role(0, hw.tx.data());
        require(stream.upload_prepared_grid(hw.tx.data(), grid_bytes), "DRAIN_UPLOAD_FAILED");
        hw.timeline.tx_complete_ns = mono();
        s.stats.put("upload_ms",(hw.timeline.tx_complete_ns-hw.timeline.tx_start_ns)/1e6-s.stats.get<double>("arm_commands_ms"));
        ++record.transmitted_waveforms;
        while (received < s.copies) {
            require(!s.stop_requested(), "BURST_STOP_OR_DEADLINE");
            const auto start = mono();
            auto report = stream.collect_drain_grid(iq);
            observations.push_back({std::move(report), start, mono()});
            const auto& r = observations.back().transport;
            if (r.status == helix::udp_receive_status::timeout_no_data && !r.received_bytes &&
                r.datagrams.empty() && !r.desynchronized) break;
            require(r.status == helix::udp_receive_status::complete,
                    std::string("RX_INCOMPLETE:") + helix::udp_receive_status_name(r.status));
            s.stats.put("drain_received", ++received);
            packed.write(reinterpret_cast<const char*>(iq.data()),iq.size());
            packed.flush(); // preserve the arriving window even if a later stamp or DONE check fails
            require(packed.good(),"PACK_WRITE");
            s.packed_raw_sha.push_back(sha_bytes(iq.data(),iq.size()));
            if(received==1) record.packet_files.push_back(relative_to_cwd(packed_path));
            s.stats.put("drain_raw_grids", ++record.received_packets);
            require(r.received_bytes == grid_bytes && r.mss == 8192 && r.datagrams.size() == 12 &&
                    r.socket_overflow_reporting_enabled && r.overflow_start == r.overflow_end, "DRAIN_GRID_TRANSPORT");
        }
    } catch (const std::exception& e) {
        failure = e.what();
    }
    uint32_t status = 0;
    const bool valid = stream.receive_drain_status(status) && record_status(status);
    s.stats.put("drain_receive_save_terminal_ms",(mono()-hw.timeline.tx_complete_ns)/1e6);
    const auto raw_sync_start=mono();
    packed.close();
    require(!packed.fail(),"PACK_CLOSE");
    if(s.pending_comm.empty()) {
        if(s.defer_data) ++s.deferred_iq; // SESSION_END: the Host's session-end syncfs covers iq.bin and raw/
        else {
        fsync_file(packed_path);
        campaign_a::sync_directory(record.raw_dir);
        }
    }
    if(s.tdm) s.stats.put("raw_group_sync_ms",(mono()-raw_sync_start)/1e6);
    const auto after = capture_nic_snapshot(hw.cfg.network_interface);
    for (unsigned i = 0; i < observations.size(); ++i) {
        const auto& o = observations[i];
        hw.timeline.receive_start_ns = o.start;
        hw.timeline.receive_complete_ns = o.end;
        save_transport_report(record, hw.cfg, i, o.transport, hw.timeline, before, after);
    }
    require(valid, "DRAIN_TERMINAL_STATUS_MISSING_OR_INVALID");
    if (!failure.empty()) return failure;
    if ((status & 0xffffu) != received || bool(status & 0x10000u) != (received < s.copies))
        return "DRAIN_TERMINAL_COUNT_OR_TIMEOUT";
    const auto extra = stream.drain_stale_receive_datagrams();
    if (extra.data.datagrams || extra.metadata.datagrams) return "DRAIN_EXTRA_DATAGRAM";
    if (!after.valid) return "DRAIN_NIC_SNAPSHOT";
    for (const char* key : {"rx_dropped","rx_errors","tx_dropped","tx_errors","rx_missed_errors","rx_fifo_errors"})
        if (before.counters.at(key) != after.counters.at(key)) return "DRAIN_NIC_COUNTER_CHANGED";
    return {};
}

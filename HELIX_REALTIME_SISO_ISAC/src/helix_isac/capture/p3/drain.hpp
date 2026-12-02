// Included inside p3c. Receive the whole finite burst before file I/O or stamp POPs.
void collect_board_drain(Session& s, campaign_a::Hardware& hw, RunRecord& record) {
    constexpr size_t grid_bytes = 97440;
    struct Frame {
        std::vector<uint8_t> iq = std::vector<uint8_t>(grid_bytes);
        helix::udp_receive_report transport;
        int64_t start = 0, end = 0;
    };
    std::vector<Frame> frames(s.copies);
    auto& stream = *hw.radio->stream;
    const auto before = capture_nic_snapshot(hw.cfg.network_interface);
    require(before.valid, "DRAIN_NIC_BASELINE");
    hw.timeline.tx_start_ns = mono();
    auto record_status = [&](uint32_t word) {
        const bool valid = (word & 0xfffe0000u) == 0xd4d00000u;
        s.stats.put("drain_status_valid", valid);
        if (valid) {
            s.stats.put("drain_sent", word & 0xffffu);
            s.stats.put("drain_timeout", bool(word & 0x10000u));
        }
        return valid;
    };
    uint32_t ready = 0;
    require(stream.prepare_burst_drain(grid_bytes, s.copies, ready), "DRAIN_TX_ACK_MISSING");
    s.stats.put("drain_requests", 1);
    s.stats.put("drain_ready_word", ready);
    if (ready != (0xd4a00000u | s.copies)) {
        record_status(ready); // FPGA never accepted the first RX trigger, or READY was lost.
        throw std::runtime_error("DRAIN_NOT_READY");
    }
    // From READY until the terminal word is consumed the control socket belongs to drain.
    // Even on a short upload, STOP or missing datagram consume that word before CSR cleanup.
    unsigned attempted = 0;
    std::string failure;
    try {
        require(!s.stop_requested(), "BURST_STOP_OR_DEADLINE");
        low_time::TransactionScope role(0, hw.tx.data());
        require(stream.upload_prepared_grid(hw.tx.data(), grid_bytes), "DRAIN_UPLOAD_FAILED");
        hw.timeline.tx_complete_ns = mono();
        ++record.transmitted_waveforms;
        for (auto& frame : frames) {
            require(!s.stop_requested(), "BURST_STOP_OR_DEADLINE");
            frame.start = mono();
            frame.transport = stream.collect_drain_grid(frame.iq);
            frame.end = mono();
            ++attempted;
            if (frame.transport.status != helix::udp_receive_status::complete) {
                failure = std::string("RX_INCOMPLETE:") + helix::udp_receive_status_name(frame.transport.status);
                break;
            }
        }
    } catch (const std::exception& e) {
        failure = e.what();
    }
    uint32_t status = 0;
    stream.receive_drain_status(status);
    const bool valid = record_status(status);
    const auto after = capture_nic_snapshot(hw.cfg.network_interface);
    for (unsigned i = 0; i < attempted; ++i) {
        auto& frame = frames[i];
        const auto& r = frame.transport;
        hw.timeline.receive_start_ns = frame.start;
        hw.timeline.receive_complete_ns = frame.end;
        save_transport_report(record, hw.cfg, i, r, hw.timeline, before, after);
        if (r.status != helix::udp_receive_status::complete) continue;
        require(r.received_bytes == grid_bytes && r.mss == 8192 && r.datagrams.size() == 12 &&
                r.socket_overflow_reporting_enabled && r.overflow_start == r.overflow_end, "DRAIN_GRID_TRANSPORT");
        save_packet(record, record.raw_dir / ("Packet_" + std::to_string(i) + ".bin"), frame.iq);
        ++record.received_packets;
    }
    s.stats.put("drain_raw_grids", record.received_packets);
    require(failure.empty(), failure);
    require(valid && status == (0xd4d00000u | s.copies), "DRAIN_TERMINAL_STATUS");
    const auto extra = stream.drain_stale_receive_datagrams();
    require(!extra.data.datagrams && !extra.metadata.datagrams, "DRAIN_EXTRA_DATAGRAM");
    require(after.valid, "DRAIN_NIC_SNAPSHOT");
    for (const char* key : {"rx_dropped","rx_errors","tx_dropped","tx_errors","rx_missed_errors","rx_fifo_errors"})
        require(before.counters.at(key) == after.counters.at(key), "DRAIN_NIC_COUNTER_CHANGED");
}

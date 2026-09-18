#!/usr/bin/env python3
"""Host-only contract tests for RX6 LDPC handshake observability."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    source = (ROOT / "experiments" / "experiment_runner.cpp").read_text(
        encoding="utf-8"
    )
    axi_lite = (
        ROOT
        / "fpga/IP_REPO/5G_TESTBED/LDPC_DECODER_V2_5G_IP/src"
        / "LDPCdecoder_AXI_LITE.vhd"
    ).read_text(encoding="utf-8")

    # The evidence page is explicitly versioned and optional.  It must never
    # silently interpret the legacy all-zero readback as a counter snapshot.
    assert "kLdpcHandshakeObservabilityMagicMasked" in source
    assert "--require-ldpc-handshake-observability" in source
    assert "verify_ldpc_handshake_observability_capability" in source
    assert "failed before any TX" in source
    # Inspect the C++ JSON literals themselves; the escaped quotes must be
    # present in source so the resulting manifest records capability state.
    assert r'\"available\"' in source
    assert r'\"unavailable_reason\"' in source
    assert r'\"zero_value_semantics\"' in source

    # The old configuration map (0x00..0x2c) is preserved.  The ten status
    # words occupy a separate read-only page at 0x30..0x54.
    assert 'when b"01011" =>' in axi_lite
    for index in range(12, 22):
        assert f'when b"{index:05b}" =>' in axi_lite
    assert "OBS_STATUS0" in axi_lite and "OBS_STATUS9" in axi_lite
    assert "OBS_STATUS0 <=" not in axi_lite
    assert "OBS_STATUS9 <=" not in axi_lite
    read_mux = axi_lite[axi_lite.index('when b"01011" =>') :]
    assert "when others =>" in read_mux
    assert "reg_data_out  <= (others => '0');" in read_mux

    helper_start = source.index("void capture_ldpc_handshake_snapshot(")
    helper_end = source.index("void run_loopback(", helper_start)
    helper = source[helper_start:helper_end]
    guard = helper.index("if (!cfg.require_ldpc_handshake_observability) return;")
    register_read = helper.index("RX_LDPC_ACCEPTED_COUNT_OFFSET")
    assert guard < register_read
    assert "RX_LDPC_LASTIN_SNAPSHOT_OFFSET" in helper
    assert "RX_LDPC_CB2_ZERO_VALUE_BYTES_OFFSET" in helper

    # When a future RTL changes this capability to true, every measured RX6
    # receive will already have a correctly placed per-trigger hook.
    loopback_end = source.index(
        "void enforce_p0_sequence_transport_or_throw", helper_end
    )
    loopback = source[helper_end:loopback_end]
    receive_done = loopback.index(
        "timeline.receive_complete_ns = monotonic_timestamp_ns();",
        loopback.index("for (int i = 0; i < cfg.packets; ++i)"),
    )
    snapshot = loopback.index("capture_ldpc_handshake_snapshot(", receive_done)
    next_trigger_boundary = loopback.index("if (cfg.pre_ce_enable)", receive_done)
    assert receive_done < snapshot < next_trigger_boundary

    preflight = loopback.index(
        "verify_ldpc_handshake_observability_capability(",
        loopback.index("auto radio = helix::helix"),
    )
    first_warmup_or_measurement = loopback.index("radio.stream->transmit(")
    assert preflight < first_warmup_or_measurement

    print("runner LDPC handshake observability contract PASS (host-only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

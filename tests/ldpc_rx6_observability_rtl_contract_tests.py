#!/usr/bin/env python3
"""Static contract checks for the passive RX6 LDPC evidence page.

These checks deliberately prove only source-level properties.  They do not
claim that an undeployed BOOT exposes the registers; the runner's magic-word
preflight is the corresponding board-side boundary.
"""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
IP = ROOT / "fpga/IP_REPO/5G_TESTBED/LDPC_DECODER_V2_5G_IP"


def main() -> int:
    core = (IP / "src/LDPCdecoder_top_v2.vhd").read_text(encoding="utf-8")
    axi = (IP / "src/LDPCdecoder_AXI_LITE.vhd").read_text(encoding="utf-8")
    wrapper = (IP / "src/LDPCdecoder_top_v2_wrp.vhd").read_text(
        encoding="utf-8"
    )
    component = (IP / "component.xml").read_text(encoding="utf-8")

    # The passive capture samples the exact existing SD-FEC acceptance gate;
    # it must not drive a pre-existing handshake/data-path signal.
    capture_start = core.index("observability_capture: process(clk)")
    capture_end = core.index("observability_status0 <=", capture_start)
    capture = core[capture_start:capture_end]
    assert "if b4_valid_r = '1' and b5_ready = '1' then" in capture
    assert "elsif b4_valid_r = '1' then" in capture
    assert "if lastIn = '1' then" in capture
    assert "if b3_extraRe = '1' then" in capture
    for forbidden_driver in (
        "b4_valid_r <=",
        "b4_last_r <=",
        "b4_data_r <=",
        "b5_ready <=",
        "b3_ready <=",
        "validOutHD_r <=",
    ):
        assert forbidden_driver not in capture, forbidden_driver

    # Exact measurement semantics: literal-zero data stays distinct from the
    # source-side zero-substitution state, avoiding an invalid provenance
    # claim across the legacy deinterleaving FIFO.
    assert "A zero-valued payload is recorded as such" in core
    assert "observability_zero_substitution_seen" in core
    assert "observability_cb_zero_value_bytes" in core

    # Legacy configuration words are still indices 0..11; status begins at
    # index 12 (0x30) and reads through index 21 (0x54).  No status word is
    # writable by the AXI-Lite write decoder.
    assert "constant OPT_MEM_ADDR_BITS : integer := 4;" in axi
    for index in range(12):
        assert f'when b"{index:05b}" =>' in axi
    for index in range(12, 22):
        assert f'when b"{index:05b}" =>' in axi
    assert "OBS_STATUS0 <=" not in axi
    assert "OBS_STATUS9 <=" not in axi
    assert "C_S00_AXI_ADDR_WIDTH\t: integer\t:= 7" in wrapper
    # Decoder counters and AXI-Lite are in different clock domains.  The
    # read-only page must consume a two-stage synchronized copy, never the
    # direct decoder-domain values.
    assert "observability_status_cdc: process(s00_axi_aclk)" in wrapper
    assert "observability_status_meta <= observability_status_async;" in wrapper
    assert "observability_status_sync <= observability_status_meta;" in wrapper
    assert "OBS_STATUS0 => observability_status_sync(0)" in wrapper
    assert "observability_status9 => observability_status_async(9)" in wrapper
    assert "OBS_STATUS0 => observability_status_async(0)" not in wrapper
    assert "MODELPARAM_VALUE.C_S00_AXI_ADDR_WIDTH\">7<" in component
    assert "PARAM_VALUE.C_S00_AXI_ADDR_WIDTH\">7<" in component
    assert component.count(
        "spirit:dependency=\"(spirit:decode(id(&apos;MODELPARAM_VALUE.C_S00_AXI_ADDR_WIDTH&apos;)) - 1)\">6</spirit:left>"
    ) == 2

    print("RX6 LDPC passive observability RTL contract PASS (host-only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

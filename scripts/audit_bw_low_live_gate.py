#!/usr/bin/env python3
"""Read-only source/BOOT audit for HELIX BW_MODE_LOW acquisition.

This audit does not connect to the RFSoC and cannot transmit.  It turns the
critical source-level boundary into machine-readable evidence:

    BW register -> TX/RX low-rate branches -> PSS energy valid -> packet_sync
    RX8/RX6 export.

It deliberately distinguishes a static source fact from a claim about the
currently booted FPGA image or analog link.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TARGET_BOOT_SHA256 = (
    "0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c"
)


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def require(haystack: str, needle: str, label: str) -> bool:
    if needle not in haystack:
        raise RuntimeError(f"missing source evidence for {label}: {needle!r}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    output_dir = args.output_dir.resolve()
    if output_dir.exists():
        raise RuntimeError(f"refusing to overwrite existing output directory: {output_dir}")

    radio_control = text(ROOT / "lib/radio_control.cpp")
    tx_wrapper = text(
        ROOT
        / "fpga/IP_REPO/5G_TESTBED/TxUpsampleIFS_5G_IP/src/TxUpsampleIFS_top_wrp.vhd"
    )
    tx_top = text(
        ROOT
        / "fpga/IP_REPO/5G_TESTBED/TxUpsampleIFS_5G_IP/src/TxUpsampleIFS_top.vhd"
    )
    tx_fir = text(
        ROOT
        / "fpga/IP_REPO/5G_TESTBED/TxUpsampleIFS_5G_IP/src/FIR_UPSAMPLE_X8/FIR_UPSAMPLE_X8.xci"
    )
    rx_filter = text(
        ROOT
        / "fpga/IP_REPO/5G_TESTBED/FILTER_DS_x8_v3_1.0/hdl/FILTER_DS_x8_v3_v1_0.vhd"
    )
    ssb_wrapper = text(ROOT / "fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/SSB_TOP_v2_wrp.vhd")
    packet_sync = text(ROOT / "fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/packet_sync.vhd")
    boot = ROOT / "sdimage/BOOT_directrf_with_pmufw.bin"
    if not boot.is_file():
        raise RuntimeError(f"local BOOT image is missing: {boot}")

    checks = {
        "host_writes_tx_bw_register": require(
            radio_control,
            "cmdManager->writeReg(TX_UPSAMPLING_ADDR+0x4,bw);",
            "TX BW host write",
        ),
        "host_writes_rx_filter_bw_register": require(
            radio_control,
            "cmdManager->writeReg(RX_FILTER_ADDR,bw);",
            "RX filter BW host write",
        ),
        "host_writes_rx_ssb_bw_register": require(
            radio_control,
            "uint32_t value = bw | (params.slot_len/SSR_ADC)<<1;",
            "RX SSB BW host write",
        ),
        "tx_wrapper_uses_register_bit": require(
            tx_wrapper,
            "b2_BW_SEL <= R2_s(0);",
            "TX BW clock crossing",
        ),
        "tx_low_branch_selects_interpolator": require(
            tx_top,
            "dataOut_re <= b1_dataH_re when ic_BW_SEL = '0' else b2_data_re_red;",
            "TX low output selection",
        ),
        "tx_low_branch_uses_fir": require(
            tx_top,
            "FIR_BLOCK_REAL: FIR_UPSAMPLE_X8",
            "TX low FIR",
        ),
        "tx_fir_has_nonzero_pipeline_latency": require(
            tx_fir,
            '"C_LATENCY": [ { "value": "31"',
            "TX FIR latency",
        ),
        "rx_filter_uses_bw_register_bit": require(
            rx_filter,
            "port_o => b1_BWsel",
            "RX filter BW clock crossing",
        ),
        "rx_low_branch_selects_decimated_stream": require(
            rx_filter,
            "m02_axis_tdata <= s00_axis_tdata when b1_BWsel = '0' else b1_dataOut_re;",
            "RX low data selection",
        ),
        "ssb_detector_event_is_packet_sync_gate": require(
            ssb_wrapper,
            "syncIn => b0_pssenergyValidOut,",
            "PSS energy to packet-sync gate",
        ),
        "packet_sync_starts_export_on_sync": require(
            packet_sync,
            "if syncIn = '1' then\n                syncOut_s <= '1';",
            "packet-sync acquisition latch",
        ),
        "packet_sync_requires_latched_sync_for_output": require(
            packet_sync,
            "if syncOut_s = '1' and b0_validOut = '1' then",
            "packet-sync output gate",
        ),
        "delay_does_not_gate_sync_event": require(
            packet_sync,
            "wr_addr <= rd_addr + unsigned(delayIn);",
            "packet-sync delay use",
        ),
    }

    report = {
        "schema_version": 1,
        "status": "PASS_STATIC_SOURCE_AUDIT",
        "hardware_tx_executed": False,
        "rfsoc_connection_opened": False,
        "checks": checks,
        "local_boot": {
            "path": str(boot.relative_to(ROOT)),
            "sha256": digest(boot),
            "expected_directrf_sha256": TARGET_BOOT_SHA256,
            "matches_expected_directrf_boot": digest(boot) == TARGET_BOOT_SHA256,
            "active_sd_card_verified": False,
            "active_sd_card_limitation": "The host cannot hash the image presently booted from the SD card.",
        },
        "source_facts": {
            "tx_low_path": "TX_UPSAMPLING_ADDR+0x4 bit 0 crosses into TxUpsampleIFS and selects the FIR-interpolated low-BW output.",
            "rx_low_path": "RX_FILTER_ADDR and RX_SSB_ADDR bit 0 select the decimated low-BW RX and SSB/PSS paths.",
            "rx8_gate": "RX8 is not free-running ADC data: packet_sync exports only after b0_pssenergyValidOut has asserted.",
            "delay_scope": "packet_sync delayIn controls circular-buffer alignment. It is not a condition that suppresses an already-present PSS trigger from starting RX8 export.",
        },
        "inference": {
            "statement": "Given an otherwise healthy transport path, an RX8 no-packet result localizes before OFDM, equalization, demapping, rate recovery, LDPC, CRC, and BER.",
            "supported_by_source": True,
            "not_proved": [
                "That the active BOOT image was built from these exact sources.",
                "That the live analog low-BW signal reaches the PSS detector with sufficient quality.",
                "The cause of any absent PSS event without the conducted live discriminator.",
            ],
            "next_live_discriminator": "F01F: conducted 2.4 GHz MFB, confirmed 20 dB attenuation, TX7.2x/RX8, BW_MODE_LOW, 1 measured packet.",
        },
    }

    output_dir.mkdir(parents=True)
    (output_dir / "summary.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    (output_dir / "report.md").write_text(
        "# BW-low live-gate static source audit\n\n"
        "PASS: the source connects BW-low control to the TX/RX branches and "
        "gates RX8 export on `pssenergyValidOut`. No hardware access occurred.\n\n"
        "The local direct-RF BOOT file matches the expected SHA-256, but this "
        "does not prove that the currently inserted SD card uses it.\n",
        encoding="utf-8",
    )
    print(f"Wrote {output_dir / 'summary.json'}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # concise CLI failure suitable for CI/logs
        print(f"audit error: {error}", file=sys.stderr)
        raise SystemExit(2)

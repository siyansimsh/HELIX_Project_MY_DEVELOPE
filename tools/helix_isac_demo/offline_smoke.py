"""Host-only JPEG fragment through HELIX TX7.2x -> synthetic RX7.2x -> decoder.

Run from the repository root with ``python3 -m tools.helix_isac_demo.offline_smoke
--output results/<new-name>``.  This invokes MATLAB and writes a fresh result
root.  It performs no board, UDP, or RF operation.  Both JPEG frames pass
through the synthetic RX grid and Host decoder.  The missing fragment is
deliberately dropped *after* decode to test application recovery.
"""

from __future__ import annotations

import argparse
from io import BytesIO
import json
from pathlib import Path
import random
import sys
import time

from PIL import Image, ImageDraw

from .framing import FrameAssembler, fragment_frame, pack_frame_tbs, validated_fragment_payload

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
from helix_host import analysis, application, archive  # noqa: E402
from helix_host.common import checked, descriptor, load, new_root, put, seal, sha  # noqa: E402


REQUEST = dict(profile="exact4900_bwlow", modulation="QPSK", n_re=145,
               tx_split="7.2x", rx_split="7.2x")


def fixture_jpeg() -> bytes:
    image = Image.new("RGB", (96, 64), (38, 86, 127))
    draw = ImageDraw.Draw(image)
    draw.rectangle((6, 6, 89, 57), outline=(255, 234, 91), width=2)
    draw.text((12, 25), "HOST SYNTHETIC", fill=(255, 255, 255))
    stream = BytesIO()
    image.save(stream, "JPEG", quality=75, optimize=True)
    return stream.getvalue()


def loss_fixture_jpeg() -> bytes:
    rng = random.Random(20261112)
    image = Image.frombytes("L", (128, 96), rng.randbytes(128 * 96))
    stream = BytesIO()
    image.save(stream, "JPEG", quality=82)
    return stream.getvalue()


def run(output: Path) -> Path:
    root = new_root(output, "isac_jpeg_offline")
    start = time.perf_counter_ns()
    try:
        inputs = root / "inputs"
        inputs.mkdir()
        capture_time_ns = time.time_ns()  # Synthetic fixture creation clock, not a camera/RF timestamp.
        jpeg = fixture_jpeg()
        payloads = fragment_frame(101, capture_time_ns, jpeg)
        if len(payloads) != 1:
            raise RuntimeError("small JPEG fixture must fit one inner fragment")
        source_jpeg = inputs / "frame_101_synthetic.jpg"
        source_jpeg.write_bytes(jpeg)
        fragment = inputs / "frame_101_fragment.bin"
        fragment.write_bytes(payloads[0])

        t0 = time.perf_counter_ns()
        plan_root = application.prepare(fragment, "bytes", REQUEST, root / "plan", max_chunks=1)
        prepare_seconds = (time.perf_counter_ns() - t0) / 1e9
        plan = load(plan_root / "plan.json")
        prepared_tb = checked(plan_root, plan["application"]["tbs"][0])
        if prepared_tb.read_bytes() != pack_frame_tbs(101, capture_time_ns, jpeg)[0]:
            raise RuntimeError("application.prepare P0 TB differs from frame fragment TB")

        t0 = time.perf_counter_ns()
        run_root = archive.run(plan_root / "plan.json", root / "synthetic_rx", mode="synthetic", reference=False)
        grid_seconds = (time.perf_counter_ns() - t0) / 1e9
        t0 = time.perf_counter_ns()
        decoded = analysis.decode(run_root)
        decode_seconds = (time.perf_counter_ns() - t0) / 1e9
        _, summary, analysis_dir = analysis.validated_analysis(run_root, decoded)
        if summary["provenance_kind"] != "SYNTHETIC_DIGITAL_PATH_STIMULUS" or len(summary["packets"]) != 1:
            raise RuntimeError("unexpected decoder provenance or packet count")
        packet = summary["packets"][0]
        if packet["status"] != "decoded" or packet["nr_tb_crc_pass"] is not True or packet["code_block_crc_errors"] != [0, 0, 0]:
            raise RuntimeError("Host decoder did not produce CB/TB CRC PASS")
        received_tb = checked(analysis_dir, packet["decoded_tb"], 2688)
        if sha(received_tb) != sha(prepared_tb):
            raise RuntimeError("decoded TB differs from prepared fragment TB")
        received_payload = validated_fragment_payload(received_tb.read_bytes())
        if received_payload != payloads[0]:
            raise RuntimeError("decoded P0 payload differs from JPEG fragment")

        t0 = time.perf_counter_ns()
        assembled = application.assemble(run_root, decoded)
        file_receipt, _, assembled_file = application.verify(run_root)
        assemble_seconds = (time.perf_counter_ns() - t0) / 1e9
        if assembled_file.read_bytes() != payloads[0]:
            raise RuntimeError("anti-copy P0 file assembler differs from inner fragment")

        loss = root / "loss_fixture"
        loss.mkdir()
        lost_jpeg = loss_fixture_jpeg()
        lost_source = loss / "frame_100_synthetic.jpg"
        lost_source.write_bytes(lost_jpeg)
        lost_payloads = fragment_frame(100, capture_time_ns - 40_000_000, lost_jpeg)
        if len(lost_payloads) < 3:
            raise RuntimeError("loss fixture needs at least three fragments")
        loss_stream = loss / "frame_100_fragment_stream.bin"
        loss_stream.write_bytes(b"".join(lost_payloads))
        t0 = time.perf_counter_ns()
        loss_plan = application.prepare(loss_stream, "bytes", REQUEST, root / "loss_plan",
                                        max_chunks=len(lost_payloads))
        loss_prepare_seconds = (time.perf_counter_ns() - t0) / 1e9
        loss_plan_doc = load(loss_plan / "plan.json")
        expected_tbs = pack_frame_tbs(100, capture_time_ns - 40_000_000, lost_jpeg)
        for index, expected_tb in enumerate(expected_tbs):
            if checked(loss_plan, loss_plan_doc["application"]["tbs"][index]).read_bytes() != expected_tb:
                raise RuntimeError(f"multi-fragment P0 TB {index} differs from application.prepare")
        t0 = time.perf_counter_ns()
        loss_run = archive.run(loss_plan / "plan.json", root / "loss_synthetic_rx",
                               mode="synthetic", reference=False)
        loss_grid_seconds = (time.perf_counter_ns() - t0) / 1e9
        t0 = time.perf_counter_ns()
        loss_decoded = analysis.decode(loss_run)
        loss_decode_seconds = (time.perf_counter_ns() - t0) / 1e9
        _, loss_summary, loss_analysis = analysis.validated_analysis(loss_run, loss_decoded)
        if len(loss_summary["packets"]) != len(lost_payloads):
            raise RuntimeError("multi-fragment Host decoder packet count mismatch")
        t0 = time.perf_counter_ns()
        application.assemble(loss_run, loss_decoded)
        loss_file_receipt, _, loss_assembled = application.verify(loss_run)
        loss_assemble_seconds = (time.perf_counter_ns() - t0) / 1e9
        if loss_assembled.read_bytes() != loss_stream.read_bytes():
            raise RuntimeError("multi-fragment anti-copy P0 file assembly mismatch")
        assembler = FrameAssembler(timeout_ns=1_000_000)
        first_arrival_ns = 100_000_000  # Controlled monotonic test clock, not RF time.
        skipped_index = 1
        loss_decoded_tbs = []
        for index, loss_packet in enumerate(loss_summary["packets"]):
            if loss_packet["packet_index"] != index or loss_packet["nr_tb_crc_pass"] is not True or loss_packet["code_block_crc_errors"] != [0, 0, 0]:
                raise RuntimeError(f"multi-fragment Host decode failed at TB {index}")
            tb_file = checked(loss_analysis, loss_packet["decoded_tb"], 2688)
            if tb_file.read_bytes() != expected_tbs[index]:
                raise RuntimeError(f"multi-fragment Host decoded TB {index} differs")
            loss_decoded_tbs.append(descriptor(tb_file))
            if index != skipped_index:
                if assembler.ingest(validated_fragment_payload(tb_file.read_bytes()), first_arrival_ns + index) is not None:
                    raise RuntimeError("incomplete frame was delivered")
        gaps = assembler.expire(first_arrival_ns + 1_000_001)
        if len(gaps) != 1 or gaps[0].frame_id != 100 or gaps[0].reason != "fragment_timeout":
            raise RuntimeError("missing middle fragment did not time out")
        completed = assembler.ingest(received_payload, first_arrival_ns + 1_000_002)
        if completed is None or completed.frame_id != 101 or completed.jpeg != jpeg:
            raise RuntimeError("Host-decoded frame did not update after missing fragment")
        received_jpeg = root / "received_frame_101.jpg"
        received_jpeg.write_bytes(completed.jpeg)
        with Image.open(received_jpeg) as image:
            image.load()
            if image.size != (96, 64):
                raise RuntimeError("received JPEG dimensions changed")

        receipt = dict(
            contract="HELIX_ISAC_JPEG_HOST_SMOKE_V1",
            status="HOST_SYNTHETIC_JPEG_FRAME_PASS",
            source_mode="SYNTHETIC_TEST",
            decoded_chain="actual Host TX7.2x waveform -> identity synthetic RX7.2x grid -> MATLAB Host decode -> P0 CRC/identity -> JPEG frame",
            actual_rf_tx=0, hardware_accessed=False, live_ota=False,
            timing_scope="Host wall time includes MATLAB startup; not RF airtime or end-to-end latency",
            timings_seconds=dict(prepare=prepare_seconds, synthetic_grid=grid_seconds,
                                 decode=decode_seconds, assemble=assemble_seconds,
                                 loss_frame_prepare=loss_prepare_seconds,
                                 loss_frame_synthetic_grid=loss_grid_seconds,
                                 loss_frame_decode=loss_decode_seconds,
                                 loss_frame_assemble=loss_assemble_seconds,
                                 total=(time.perf_counter_ns() - start) / 1e9),
            frame=dict(frame_id=101, capture_time_ns=capture_time_ns,
                       capture_time_meaning="synthetic fixture creation Unix time",
                       jpeg=descriptor(source_jpeg), received_jpeg=descriptor(received_jpeg),
                       received_bytes=len(completed.jpeg), inner_fragment_count=1,
                       decoded_tb=descriptor(received_tb),
                       cb_crc_errors=packet["code_block_crc_errors"], nr_tb_crc_pass=packet["nr_tb_crc_pass"]),
            loss_injection=dict(source="HOST_SYNTHETIC_RX72_DECODED_TBS_WITH_APPLICATION_DROP",
                                frame_id=100, total_fragments=len(lost_payloads),
                                intentionally_skipped_fragment=skipped_index,
                                drop_boundary="after Host CB/TB CRC PASS, before FrameAssembler.ingest",
                                all_host_decoded_tbs_crc_pass=True,
                                host_decoded_tbs=loss_decoded_tbs,
                                gap_reason=gaps[0].reason,
                                received_fragments=gaps[0].received_fragments,
                                next_frame_from_host_decode=101,
                                next_frame_delivered=True,
                                synthetic_monotonic_clock_only=True),
            evidence=dict(plan=descriptor(plan_root / "plan.json"),
                          manifest=descriptor(run_root / "manifest.json"),
                          summary=descriptor(decoded / "summary.json"),
                          file_receipt=descriptor(file_receipt),
                          assembled_fragment=descriptor(assembled_file),
                          loss_source=descriptor(lost_source),
                          loss_stream=descriptor(loss_stream),
                          loss_plan=descriptor(loss_plan / "plan.json"),
                          loss_manifest=descriptor(loss_run / "manifest.json"),
                          loss_summary=descriptor(loss_decoded / "summary.json"),
                          loss_file_receipt=descriptor(loss_file_receipt),
                          loss_assembled=descriptor(loss_assembled)),
        )
        target = root / "RECEIPT.json"
        put(target, receipt)
        seal(target)
        return target
    except Exception as error:
        put(root / "FAILED.json", dict(status="HOST_SYNTHETIC_JPEG_FRAME_FAILED",
                                       error=str(error), actual_rf_tx=0, hardware_accessed=False))
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new result directory")
    args = parser.parse_args()
    print(run(args.output.resolve()), flush=True)


if __name__ == "__main__":
    main()

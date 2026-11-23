#!/usr/bin/env python3
"""Isolated frame-101 P3 native package preparation; never operates the board.

The existing 47-chunk MP4 package is immutable.  This derives one new plan and
one binary linked to the same archived P3 output-complete acquisition object.
The runner's live authority contract still requires a separately reviewed
single-chunk parent campaign; this tool deliberately offers only offline
identity/layout verification.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
P3 = ROOT / "research/HELIX_P3_MP4_OUTPUT_POLL_BUFFER_20261111_001"
FIXTURE = ROOT / "results/isac_jpeg_offline_20261112_003"
APP = FIXTURE / "plan/plan.json"
JPEG = FIXTURE / "inputs/frame_101_synthetic.jpg"
ADAPTER = P3 / "host/p3_application_adapter.o"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def desc(path: Path) -> dict:
    path = path.resolve(strict=True)
    return {"path": str(path), "size_bytes": path.stat().st_size, "sha256": sha(path)}


def require_executable(path: Path) -> None:
    """Content hashes do not cover the mode required by live_capture.sh."""
    if not (path.is_file() and path.stat().st_mode & 0o111 and os.access(path, os.X_OK)):
        raise PermissionError("P3_RUNNER_NOT_EXECUTABLE: " + str(path))


def read(path: Path) -> dict:
    return json.loads(path.read_text())


def write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def check_descriptor(value: dict) -> Path:
    path = Path(value["path"]).resolve(strict=True)
    if desc(path) != value:
        raise ValueError("descriptor changed: " + str(path))
    return path


def run_command(command: list[str], log: Path) -> None:
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("w") as stream:
        result = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f"command failed ({result.returncode}): {command[0]}; see {log}")


def frame_source() -> tuple[dict, Path, Path]:
    sys.path.insert(0, str(ROOT))
    from scripts import helix_p0_protocol as p0
    from tools.helix_isac_demo.framing import FrameAssembler
    app = read(APP)
    frame = app["application"]
    assert frame["kind"] == "bytes" and frame["total_chunks"] == 1
    tb = APP.parent / frame["tbs"][0]["path"]
    wave = APP.parent / frame["waveforms"][0]["path"]
    assert desc(tb)["sha256"] == frame["tbs"][0]["sha256"]
    assert desc(wave)["sha256"] == frame["waveforms"][0]["sha256"]
    payload = p0.validate_transport_block(tb.read_bytes()).payload
    assert len(payload) == 1878 and sha(JPEG) == hashlib.sha256(JPEG.read_bytes()).hexdigest()
    assembler = FrameAssembler()
    complete = assembler.ingest(payload, now_ns=1)
    assert complete is not None and complete.frame_id == 101
    assert complete.jpeg == JPEG.read_bytes() and len(complete.jpeg) == 1798
    assert len(wave.read_bytes()) == 97440
    return app, tb, wave


def prepare(out: Path) -> None:
    out = out.resolve()
    if out.exists():
        raise FileExistsError("single-use package output exists: " + str(out))
    out.mkdir(parents=True)
    app, tb, wave = frame_source()
    source_plan = read(P3 / "p3/acquisition_001/plans/CHUNK_0_PLAN.json")
    source_spec = read(P3 / "p3/acquisition_001/RUNNER_SPEC.json")
    # Use the exact tested newline-per-signed-int16 TX text conversion.
    text_path = out / "waveform_text/Waveform_0.txt"
    text_path.parent.mkdir(parents=True)
    data = wave.read_bytes()
    text_path.write_text("".join(f"{v[0]}\n" for v in struct.iter_unpack("<h", data)))
    assert len(data) == 97440 and text_path.stat().st_size > 0
    plan = copy.deepcopy(source_plan)
    app_desc = desc(APP)
    plan.update(
        parent_plan=str(APP.resolve()),
        parent_plan_sha256=app_desc["sha256"],
        chunk_index=0,
        total_chunks=1,
        application_plan=app_desc,
        measured_waveform=desc(wave),
        measured_text=desc(text_path),
        expected_tb=desc(tb),
        offset_bytes=0,
        valid_length_bytes=1878,
        file_sha256=app["application"]["sha256"],
        file_id=app["application"]["file_id"],
    )
    profile = APP.parent / app["resolved"]["artifacts"]["phy_contract.json"]["path"]
    plan["host_application_profile"]["profile_contract"] = desc(profile)
    plan["host_application_profile"]["application_plan_sha256"] = app_desc["sha256"]
    plan_path = out / "plans/CHUNK_0_PLAN.json"
    write(plan_path, plan)
    spec = copy.deepcopy(source_spec)
    spec.update(
        scope="P3_ISAC_FRAME101_ONE_CHUNK_HOST_PREP_NOT_RF_VALIDATED",
        total_chunks=1,
        application_plan=app_desc,
        chunk_plan_sha256={"0": sha(plan_path)},
    )
    pins = {item["path"]: item["sha256"] for item in spec["pinned_files"]}
    for item in (app_desc, desc(tb), desc(wave), desc(text_path), desc(plan_path), desc(profile)):
        pins[item["path"]] = item["sha256"]
    spec["pinned_files"] = [{"path": p, "sha256": h} for p, h in sorted(pins.items())]
    spec_path = out / "RUNNER_SPEC.json"
    write(spec_path, spec)
    source = (P3 / "source/p3_main.cpp").read_text()
    source = source.replace('#include "offline_timing_fixture.inc"\n', '')
    start = source.index('        if(mode=="--offline-timing")')
    end = source.index('        if(mode=="--offline-boot-check")', start)
    source = source[:start] + source[end:]
    original_spec = str(P3 / "p3/acquisition_001/RUNNER_SPEC.json")
    assert source.count(original_spec) == 1
    source = source.replace(original_spec, str(spec_path))
    source, count = re.subn(r'(?<=entry_spec_sha=")[a-f0-9]{64}', sha(spec_path), source)
    assert count == 1
    source_path = out / "source/p3_main.cpp"
    source_path.parent.mkdir()
    source_path.write_text(source)
    package = {
        "contract": "HELIX_ISAC_P3_ONE_CHUNK_PACKAGE_V1",
        "scope": "HOST_PACKAGE_AND_NATIVE_OFFLINE_LAYOUT_ONLY",
        "source": "FIRST_ROUND_SYNTHETIC_FRAME101",
        "frame_id": 101,
        "jpeg": desc(JPEG),
        "jpeg_bytes": 1798,
        "inner_payload_bytes": 1878,
        "application_plan": app_desc,
        "expected_tb": desc(tb),
        "measured_waveform": desc(wave),
        "measured_text": desc(text_path),
        "profile_contract": desc(profile),
        "chunk_plan": desc(plan_path),
        "runner_spec": desc(spec_path),
        "main_source": desc(source_path),
        "p3_adapter_object": desc(ADAPTER),
        "old_mp4_package": desc(P3 / "p3/acquisition_001/BINDING.json"),
        "new_rf_tx": 0,
        "live_authority_prepared": False,
    }
    write(out / "ONE_CHUNK_PACKAGE.json", package)
    print(out)


def build(out: Path) -> None:
    out = out.resolve(strict=True)
    package = read(out / "ONE_CHUNK_PACKAGE.json")
    check_package(out)
    if (out / "build/isac_runner").exists():
        raise FileExistsError("binary already exists")
    source = check_descriptor(package["main_source"])
    old = read(P3 / "receipts/compile_main.json")["argv"]
    command = [
        str(out / "build/main.d") if arg == str(P3 / "build/main.d") else
        str(source) if arg == str(P3 / "source/p3_main.cpp") else
        str(out / "build/main.raw.o") if arg == str(P3 / "build/main.raw.o") else arg
        for arg in old
    ]
    (out / "build").mkdir(exist_ok=True)
    run_command(command, out / "logs/compile.log")
    old_symbols = P3 / "build/localize_helpers.txt"
    run_command(
        ["objcopy", "--localize-symbols=" + str(old_symbols),
         str(out / "build/main.raw.o"), str(out / "build/main.o")],
        out / "logs/localize.log",
    )
    old_link = read(P3 / "receipts/link_main.json")["argv"]
    command = [
        str(out / "build/main.o") if arg == str(P3 / "build/main.o") else
        str(out / "build/isac_runner") if arg == str(P3 / "p3/acquisition_001/build/mp4_runner") else
        "-Wl,-Map=" + str(out / "build/link.map") if arg.startswith("-Wl,-Map=") else arg
        for arg in old_link
    ]
    run_command(command, out / "logs/link.log")
    binary = out / "build/isac_runner"
    package["binary"] = desc(binary)
    package["build_source"] = desc(source)
    package["build_main_object"] = desc(out / "build/main.o")
    package["build_log"] = desc(out / "logs/link.log")
    write(out / "ONE_CHUNK_PACKAGE.json", package)
    print(binary)


def check_package(out: Path) -> dict:
    out = out.resolve(strict=True)
    package = read(out / "ONE_CHUNK_PACKAGE.json")
    assert package["contract"] == "HELIX_ISAC_P3_ONE_CHUNK_PACKAGE_V1"
    for key in ("jpeg", "application_plan", "expected_tb", "measured_waveform",
                "measured_text", "profile_contract", "chunk_plan", "runner_spec",
                "main_source", "p3_adapter_object", "old_mp4_package"):
        check_descriptor(package[key])
    plan = read(Path(package["chunk_plan"]["path"]))
    spec = read(Path(package["runner_spec"]["path"]))
    app, tb, wave = frame_source()
    assert plan["total_chunks"] == spec["total_chunks"] == app["application"]["total_chunks"] == 1
    assert spec["chunk_plan_sha256"] == {"0": package["chunk_plan"]["sha256"]}
    assert plan["expected_tb"] == package["expected_tb"] and plan["measured_waveform"] == package["measured_waveform"]
    assert plan["application_plan"] == spec["application_plan"] == package["application_plan"]
    assert plan["profile"] == read(P3 / "p3/acquisition_001/plans/CHUNK_0_PLAN.json")["profile"]
    assert package["jpeg_bytes"] == JPEG.stat().st_size == 1798
    assert package["inner_payload_bytes"] == 1878
    assert desc(tb) == package["expected_tb"] and desc(wave) == package["measured_waveform"]
    assert spec["scope"] == "P3_ISAC_FRAME101_ONE_CHUNK_HOST_PREP_NOT_RF_VALIDATED"
    for pin in spec["pinned_files"]:
        if sha(Path(pin["path"])) != pin["sha256"]:
            raise ValueError("P3 pinned file changed: " + pin["path"])
    if "binary" in package:
        check_descriptor(package["binary"])
        require_executable(Path(package["binary"]["path"]))
    operator_binary = out / "operator/acquisition_001/build/mp4_runner"
    if operator_binary.exists():
        operator_identity = desc(operator_binary)
        if any(operator_identity[key] != package["binary"][key]
               for key in ("size_bytes", "sha256")):
            raise ValueError("P3_OPERATOR_RUNNER_IDENTITY")
        require_executable(operator_binary)
    return package


def offline_layout(out: Path) -> None:
    out = out.resolve(strict=True)
    package = check_package(out)
    if "binary" not in package:
        raise ValueError("build package before offline-layout")
    run_id = "ISAC_FRAME101_OFFLINE"
    run = out / "offline_layout" / run_id
    if run.exists():
        raise FileExistsError("offline layout already exists")
    run.mkdir(parents=True)
    plan = Path(package["chunk_plan"]["path"])
    binding = {
        "case_id": "MP4_RX72_CHUNK",
        "run_id": run_id,
        "output_root": str(run),
        "plan_sha256": sha(plan),
        "offline": True,
    }
    binding_path = run / "RUN_BINDING.json"
    write(binding_path, binding)
    binary = Path(package["binary"]["path"])
    run_command([str(binary), "--offline-layout", str(plan), str(run),
                 str(binding_path), run_id], out / "logs/offline_layout.log")
    config = read(run / "ACQUISITION_CONFIG.json")
    assert config["status"] == "MP4_RX72_CHUNK_CONFIG_DISPATCH_PASS_NO_NETWORK"
    assert int(config["chunk_index"]) == 0 and int(config["total_chunks"]) == 1
    assert int(config["actual_board_commands"]) == int(config["actual_TX"]) == 0
    assert config["measured_waveform_sha256"] == package["measured_waveform"]["sha256"]
    receipt = {
        "status": "P3_FRAME101_NATIVE_OFFLINE_LAYOUT_PASS",
        "scope": "HOST_OFFLINE_NO_RF",
        "package": desc(out / "ONE_CHUNK_PACKAGE.json"),
        "runner": package["binary"],
        "plan": package["chunk_plan"],
        "expected_tb": package["expected_tb"],
        "frame_id": 101,
        "jpeg_sha256": package["jpeg"]["sha256"],
        "config": desc(run / "ACQUISITION_CONFIG.json"),
        "new_rf_tx": 0,
        "board_commands": 0,
        "live_authority_prepared": False,
    }
    write(out / "OFFLINE_LAYOUT_RECEIPT.json", receipt)
    print(json.dumps(receipt, indent=2))


def prepare_parent(out: Path) -> None:
    """Copy the actual P3 identity chain and derive a one-child proposal path.

    The copied acquisition remains offline/inactive.  E1 campaign and live
    dispatch require a separately reviewed single-chunk operator policy.
    """
    out = out.resolve(strict=True)
    package = check_package(out)
    if "binary" not in package or not (out / "OFFLINE_LAYOUT_RECEIPT.json").is_file():
        raise ValueError("native offline layout receipt required")
    operator = out / "operator"
    if operator.exists():
        raise FileExistsError("operator preparation already exists")
    operator.mkdir()
    previous = P3 / "p3"
    for name in ("parent.py", "entry_binding.py", "acquisition.py",
                 "observation_gate.py", "resource_lease.py", "e1_policy.py"):
        source = (previous / name).read_text()
        if name == "parent.py":
            source = source.replace("type(total) is int and total == 47",
                                    "type(total) is int and total == 1")
            replacement = (Path(__file__).with_name("p3_single_parent_execute.py")
                           .read_text())
            replacement = replacement[replacement.index("def _isac_verified_capture"):]
            start = source.index("def execute(proposal_path")
            end = source.index("\ndef main():", start)
            source = source[:start] + replacement + source[end:]
        if name == "entry_binding.py":
            source = source.replace("MOVIE_CHUNKS=47", "MOVIE_CHUNKS=1")
            source = source.replace(
                "from helix_host.mp4_multichunk import application_contract",
                "from helix_host.profiles import validate_plan",
            )
            source = source.replace(
                "app,_=application_contract(Path(b['application_plan']['path']))",
                "app=validate_plan(Path(b['application_plan']['path']))",
            )
            source = source.replace(
                "1929b0f358fbd05362425c64b69316e543b1b7490201462683941558b54ae19b",
                read(APP)["application"]["sha256"],
            )
        if name == "e1_policy.py":
            source = source.replace("MOVIE_CHUNKS=47", "MOVIE_CHUNKS=1")
            source = source.replace("HELIX_P3_FORMAL_MOVIE_CONDUCTED_V1",
                                    "HELIX_ISAC_SINGLE_CONDUCTED_V1")
            source = source.replace("P3_FORMAL_MOVIE_CONDUCTED_ONLY",
                                    "P3_ISAC_SINGLE_CONDUCTED_ONLY")
            source = source.replace("P3MOV_", "P3ISAC_")
        (operator / name).write_text(source)
    child = operator / "acquisition_001/child"
    child.mkdir(parents=True)
    for name in ("run_chunk.py", "live_capture.sh", "mp4_context.py",
                 "classify_mp4.py", "summarize_udp_endpoints.py"):
        shutil.copyfile(previous / "acquisition_001/child" / name, child / name)
    shutil.copyfile(Path(__file__).with_name("p3_capture_timing.py"),
                    operator / "p3_capture_timing.py")
    shutil.copyfile(Path(__file__).with_name("p3_single_entry.py"),
                    operator / "single_entry.py")
    shutil.copyfile(Path(__file__).with_name("p3_single_capture_coordinator.py"),
                    operator / "capture_coordinator.py")
    (operator / "acquisition_001/plans").mkdir()
    (operator / "acquisition_001/identities").mkdir()
    (operator / "acquisition_001/build").mkdir()
    shutil.copyfile(previous / "acquisition_001/PENDING_LIVE_COMMAND.sh",
                    operator / "acquisition_001/PENDING_LIVE_COMMAND.sh")
    shutil.copyfile(Path(package["chunk_plan"]["path"]),
                    operator / "acquisition_001/plans/CHUNK_0_PLAN.json")
    shutil.copyfile(Path(package["runner_spec"]["path"]),
                    operator / "acquisition_001/RUNNER_SPEC.json")
    source_binary = Path(package["binary"]["path"])
    operator_binary = operator / "acquisition_001/build/mp4_runner"
    shutil.copyfile(source_binary, operator_binary)
    shutil.copymode(source_binary, operator_binary)
    require_executable(operator_binary)
    plan = desc(operator / "acquisition_001/plans/CHUNK_0_PLAN.json")
    binary = desc(operator / "acquisition_001/build/mp4_runner")
    identity = read(previous / "acquisition_001/identities/CHUNK_0_IDENTITY.json")
    identity["new_runner_sha256"] = binary["sha256"]
    identity["canonical_plan_sha256"] = plan["sha256"]
    write(operator / "acquisition_001/identities/CHUNK_0_IDENTITY.json", identity)
    child_identity = desc(operator / "acquisition_001/identities/CHUNK_0_IDENTITY.json")
    version = {
        "version": "p3", "candidate": "HELIX_P3_GRID_PRELOAD_E81_001",
        "boot_image": read(previous / "VERSION.json")["boot_image"],
        "binary": binary,
        "adapter_object": desc(ADAPTER),
        "children": [{"wire_index": 0, "plan": plan, "waveform": package["measured_waveform"],
                      "expected_tb": package["expected_tb"], "identity": child_identity}],
    }
    write(operator / "VERSION.json", version)
    pins = {}
    for path in sorted(operator.glob("*.py")):
        pins[str(path.resolve())] = sha(path)
    for path in sorted(child.glob("*")):
        pins[str(path.resolve())] = sha(path)
    for path in (operator / "acquisition_001/PENDING_LIVE_COMMAND.sh",
                 operator / "acquisition_001/RUNNER_SPEC.json",
                 operator / "acquisition_001/plans/CHUNK_0_PLAN.json",
                 operator / "acquisition_001/build/mp4_runner"):
        pins[str(path.resolve())] = sha(path)
    write(operator / "acquisition_001/RUNTIME_PINS.json", pins)
    binding = read(previous / "acquisition_001/BINDING.json")
    binding.update(
        application_plan=package["application_plan"],
        profile_contract=package["profile_contract"],
        children=version["children"],
        total_chunks=1,
        order=[0],
        planned_budget={"processes": 1, "tx_reservations": 2,
                        "triggerTX": 2, "triggerRX": 1, "retries": 0},
        spec=desc(operator / "acquisition_001/RUNNER_SPEC.json"),
        runtime_pins=desc(operator / "acquisition_001/RUNTIME_PINS.json"),
        binary=binary,
        build_receipt=desc(out / "OFFLINE_LAYOUT_RECEIPT.json"),
        builder=desc(operator / "acquisition.py"),
        child_entry=desc(child / "run_chunk.py"),
        capture_launcher=desc(child / "live_capture.sh"),
        run_command=desc(operator / "acquisition_001/PENDING_LIVE_COMMAND.sh"),
        execution_authorized=False,
        live_qualification="NOT_RUN",
        actual_TX=0,
        board_commands=0,
    )
    binding_path = operator / "acquisition_001/BINDING.json"
    write(binding_path, binding)
    (operator / "acquisition_001/BINDING.json.sha256").write_text(sha(binding_path) + "\n")
    write(operator / "fast_movie/FAST_PACKAGE.json", {
        "contract": "HELIX_ISAC_P3_SINGLE_OPERATOR_PACKAGE_V1",
        "scope": "ONE_CONDUCTED_FRAME101_AWAITING_OPERATOR_ATTESTATION",
        "base_package": desc(out / "ONE_CHUNK_PACKAGE.json"),
        "acquisition_binding": desc(binding_path),
        "binary": binary,
        "chunks": 1,
        "expected_tb": package["expected_tb"],
        "expected_jpeg": package["jpeg"],
        "execution_authorized": False,
        "new_rf_tx": 0,
    })
    # Import through the isolated operator folder, as the P3 parent will do.
    sys.path.insert(0, str(operator))
    sys.path.insert(0, str(ROOT / "scripts"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("isac_single_entry_binding",
                                                   operator / "entry_binding.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    module.validate_binding(binding_path)
    entry = importlib.util.spec_from_file_location(
        "isac_single_operator_entry", operator / "single_entry.py")
    entry_module = importlib.util.module_from_spec(entry)
    assert entry.loader is not None
    entry.loader.exec_module(entry_module)
    entry_module.check()
    receipt = {
        "status": "P3_ISAC_ONE_CHILD_BINDING_PASS_NO_NETWORK",
        "scope": "HOST_PROPOSAL_ONLY_LIVE_AUTHORITY_INACTIVE",
        "binding": desc(binding_path),
        "binary": binary,
        "application_plan": package["application_plan"],
        "total_chunks": 1,
        "new_rf_tx": 0,
        "board_commands": 0,
        "operator_entry_live_qualified": False,
    }
    write(out / "PARENT_BINDING_RECEIPT.json", receipt)
    print(json.dumps(receipt, indent=2))


def inactive_check(out: Path) -> None:
    out = out.resolve(strict=True)
    proposal = out / "proposal/PROPOSAL.json"
    inactive = out / "proposal/AUTHORIZATION_INACTIVE.json"
    parent = out / "operator/parent.py"
    if (out / "INACTIVE_AUTH_GATE_RECEIPT.json").exists():
        raise FileExistsError("inactive gate already recorded")
    value = read(proposal)
    command = [
        sys.executable, str(parent), "preflight-live",
        "--proposal", str(proposal), "--authorization", str(inactive),
    ]
    env = dict(os.environ, PYTHONPATH=str(ROOT / "scripts"))
    result = subprocess.run(command, cwd=ROOT, env=env,
                            text=True, capture_output=True)
    expected = "NEW_LIVE_AUTHORIZATION_REQUIRED" in result.stderr
    no_root = not Path(value["output_root"]).exists()
    no_claim = not Path(str(inactive) + ".consumed").exists()
    if not (result.returncode != 0 and expected and no_root and no_claim):
        raise RuntimeError("inactive authorization did not stop before live preflight")
    receipt = {
        "status": "INACTIVE_AUTH_REJECTED_BEFORE_NETWORK_OR_BOARD",
        "command": command,
        "exit_code": result.returncode,
        "expected_error": "NEW_LIVE_AUTHORIZATION_REQUIRED",
        "proposal": desc(proposal),
        "inactive_authorization": desc(inactive),
        "output_root_absent": no_root,
        "single_use_claim_absent": no_claim,
        "actual_board_commands": 0,
        "actual_rf_tx": 0,
        "scope": "HOST_NEGATIVE_GATE_ONLY",
    }
    write(out / "INACTIVE_AUTH_GATE_RECEIPT.json", receipt)
    print(json.dumps(receipt, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "build", "check", "offline-layout",
                                             "prepare-parent", "inactive-check"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.output)
    elif args.command == "build":
        build(args.output)
    elif args.command == "check":
        value = check_package(args.output)
        print(json.dumps({"status": "P3_FRAME101_PACKAGE_PINS_PASS", "binary": value.get("binary"),
                          "live_authority_prepared": False}, indent=2))
    elif args.command == "offline-layout":
        offline_layout(args.output)
    elif args.command == "prepare-parent":
        prepare_parent(args.output)
    else:
        inactive_check(args.output)


if __name__ == "__main__":
    main()

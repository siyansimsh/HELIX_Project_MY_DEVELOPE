"""Decode simulated COMM wire files with the released receiver and held-out TX TB."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
PROOF = ROOT / "results/tdm3_20261208_195713/decode_proof/0059.zip"
MATLAB = "/usr/local/MATLAB/R2025b/bin/matlab"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("packets", nargs="+", type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    with ZipFile(PROOF) as archive:
        job = json.loads(archive.read("JOB.json"))
        held_out = archive.read("analysis/split7_2x/decoded_tbs/Attempt_0.tb")
    encoder = json.loads((ROOT / "results/tdm3_20261208_195713/encoder/ENCODE_JOB_00000059.json").read_bytes())
    admission = Path(encoder["admission"]["path"]).read_bytes()
    ref = json.loads(admission)["inputs"][0]
    if (digest(admission) != encoder["admission"]["sha256"] or digest(held_out) != ref["sha256"]
            or held_out != Path(ref["path"]).read_bytes()):
        raise ValueError("archived CRC-valid RF reference and encoder disagree on TB")
    job["output"] = str(out)
    job["inputs"] = []
    for index, path in enumerate(args.packets):
        data = path.read_bytes()
        if len(data) != 97440:
            raise ValueError(path)
        job["inputs"].append(dict(index=index, attempt_id=f"XSIM_{index}", path=str(path.resolve()), sha256=digest(data)))
    path = out / "JOB.json"
    path.write_text(json.dumps(job, indent=2) + "\n")
    matlab_dir = ROOT.parent / "matlab"
    with (out / "matlab.stdout").open("x") as log:
        subprocess.run([MATLAB, "-singleCompThread", "-batch",
                        f"addpath('{matlab_dir}');helix_host_backend('{path}')"],
                       cwd=out, stdout=log, stderr=subprocess.STDOUT, check=True)
    results = []
    decoded_packets = json.loads((out / "backend_summary.json").read_bytes())["packets"]
    if isinstance(decoded_packets, dict):
        decoded_packets = [decoded_packets]
    for item in decoded_packets:
        decoded = out / "decoded_tbs" / f"Attempt_{item['packet_index']}.tb"
        results.append(dict(input=job["inputs"][item["packet_index"]], crc=bool(item["crc_pass"]),
                            held_out_equal=decoded.is_file() and decoded.read_bytes() == held_out,
                            error=item.get("error")))
    passed = len(results) == len(job["inputs"]) and all(x["crc"] and x["held_out_equal"] for x in results)
    receipt = dict(status="PASS" if passed else "FAIL", backend_sha256=digest((matlab_dir / "helix_host_backend.m").read_bytes()),
                   tx_tb_sha256=digest(held_out), source_proof_sha256=digest(PROOF.read_bytes()),
                   reference_payload_used_for_decoding=False, packets=results)
    (out / "RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(results)
    if not passed:
        raise SystemExit("COMM CRC or independent encoder payload mismatch")


if __name__ == "__main__":
    main()

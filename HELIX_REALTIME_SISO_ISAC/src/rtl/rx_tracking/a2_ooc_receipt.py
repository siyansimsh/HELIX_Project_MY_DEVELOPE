"""Bind the implemented SSB OOC input copies to the functional-test sources."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from prepare_a2 import HERE, NAME, TOP


def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("board",type=Path)
    args=p.parse_args()
    board=args.board.resolve()
    root=board.parent
    cp=json.loads((root/"CHECKPOINT1_REVISED.json").read_bytes())
    if cp["status"]!="PASS":
        raise ValueError("Functional checkpoint has not passed")
    sense_path=root/"sense16_on_002/RECEIPT.json"
    if cp["source_receipts_sha256"][str(sense_path.relative_to(root))]!=digest(sense_path):
        raise ValueError("Unbound SENSE source list")
    tested=json.loads(sense_path.read_bytes())["source_hashes"]
    gen=board/NAME/(NAME+".gen")/"sources_1/bd/design_1"
    vendor=gen/"ipshared/9ecb/src"
    overlay=json.loads((board/"wrappers/WRAPPERS.json").read_bytes())
    # IPs can appear as one composite object in report_compile_order. The
    # synthesis transcript identifies the files actually elaborated behind it.
    log=board/"a2_ooc.log"
    compiled={Path(name).resolve() for name in re.findall(
        r"^INFO: \[Synth [^\]]+\] synthesizing module '[^']+' \[(.+):\d+\]\s*$",
        log.read_text(), re.MULTILINE)}
    inputs=[*(HERE/n for n in ("a2_config_link.vhd","a2_tracker.vhd","a2_packet_sync.vhd",
              "a2_snapshot.sv","a2_tx_envelope.sv")),HERE.parent/"p3plus/stamp_from_trigger.sv",
              vendor/"SSB_AXI_LITE.vhd",vendor/"SSB_TOP_v2_wrp.vhd",board/"wrappers/telemetry.sv"]
    checked={}
    for src in inputs:
        actual=digest(src)
        if not any(Path(path).name==src.name and expected==actual for path,expected in tested.items()):
            raise ValueError(f"OOC and qualified XSim input differ: {src}")
        if src.resolve() not in compiled:
            raise ValueError(f"Not found among Vivado's synthesized sources: {src}")
        checked[str(src)]=actual
    wrapper=gen/"ip"/TOP/"synth"/(TOP+".vhd")
    if (wrapper.resolve() not in compiled or digest(wrapper)!=overlay["after"][wrapper.name]
            or digest(HERE/"ssb_overlay.patch")!=overlay["patch_sha256"]):
        raise ValueError("Top wrapper or overlay patch differs from pinned source copies")
    dcp=board/(TOP+".dcp")
    receipt=dict(status="PASS",scope="SSB OOC synthesis with three observation ports and no black boxes",
        top=TOP,child_dcp_sha256=digest(dcp),qualified_functional_checkpoint_sha256=digest(root/"CHECKPOINT1_REVISED.json"),
        source_sha256=checked,wrapper_sha256=digest(wrapper),patch_sha256=overlay["patch_sha256"],
        xci_sha256=digest(board/NAME/(NAME+".srcs")/"sources_1/bd/design_1/ip"/TOP/(TOP+".xci")),
        inputs_manifest_sha256=digest(board/"wrappers/WRAPPERS.json"),
        xdc_sha256=digest(board/"ssb_original_synthesis.xdc"),order_sha256=digest(board/"compile_order.rpt"),
        synthesis_log_sha256=digest(log),utilization_sha256=digest(board/"ssb_util.rpt"))
    with (board/"OOC_RECEIPT.json").open("x") as f:
        json.dump(receipt,f,indent=2)
        f.write("\n")
    print("OOC PASS",receipt["child_dcp_sha256"])


if __name__=="__main__":
    main()

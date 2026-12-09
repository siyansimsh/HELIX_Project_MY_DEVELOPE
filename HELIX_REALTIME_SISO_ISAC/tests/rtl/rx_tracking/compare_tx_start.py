"""Observe the accepted final grid word and first DAC-valid beat on actual TX RTL."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import tempfile

from boundary_capture import HERE, SUB, TX_FIXTURE_SHA, rx
from guard32 import dump, rows, sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    out=p.parse_args().output;out.mkdir(parents=True,exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-ab-tx-"));print(work,flush=True)
    recipe=SUB/"results/tx_chain_019"
    def args(label):
        return json.loads((recipe/label/"COMMAND.json").read_text())["argv"][1:]
    src=SUB/"src/rtl/p3plus"
    tools=rx.TOOLS
    test=HERE.parent/"p3plus/replay_tb.sv"
    grid=SUB/"results/p3_replay_test_003/inputs/frame101_Waveform_0.bin"
    assert sha(grid)==TX_FIXTURE_SHA
    (work/"grid.hex").write_text("".join(f"{v:016x}\n" for v, in struct.iter_unpack("<Q",grid.read_bytes())))
    shutil.copyfile(recipe/"work/FIR_UPSAMPLE_X8.mif",work/"FIR_UPSAMPLE_X8.mif")
    vhdl=args("vhdl_compile_helix_txref")
    for i,arg in enumerate(vhdl):
        if Path(arg).name=="TxUpsampleIFS_top_observed.vhd":
            vhdl[i]=SUB/"src/rtl/p3pdu/TxUpsampleIFS_top.vhd"
        elif Path(arg).name in ("TxUpsampleIFS_AXI_LITE.vhd","TxUpsampleIFS_top_wrp.vhd"):
            vhdl[i]=src/Path(arg).name
    rx.sim(work,"xvhdl",*vhdl)
    ver=[src/Path(x).name if Path(x).name in ("tx_buffer_top.v","p3_event_bridge.sv") else x
         for x in args("rtl_compile_helix_txref")]
    rx.sim(work,"xvlog",*ver,src/"telemetry.sv")
    bench=work/"tx_anchor.sv"
    bench.write_text(test.read_text()+"""
module tx_anchor;
  replay_tb b();
  integer rf_tick=0, committed=-1, effective=-1;
  reg last_commit=0;
  always @(posedge b.clk) begin
    rf_tick=rf_tick+1;
    if(b.resetn && b.p3_commit) begin
      if(committed>=0 || !b.grid_last || !b.grid_valid || !b.buffer_ready) $fatal(1,"commit identity");
      committed=rf_tick; effective=b.applied>1 ? b.applied : 1;
    end
    if(last_commit && b.buffer_dut.remaining!==effective) $fatal(1,"effective N not latched");
    last_commit=b.resetn && b.p3_commit;
    if(b.resetn && b.dac_valid) begin
      if(committed<0 || effective!=2 || rf_tick<=committed) $fatal(1,"no valid commit before emit");
      $display("TX_START commit=%0d first=%0d lead=%0d n=%0d",committed,rf_tick,rf_tick-committed,effective);
      $finish;
    end
  end
endmodule
""")
    rx.sim(work,"xvlog","--sv",bench,tools.parent/"data/verilog/src/glbl.v")
    elab=args("elaborate")
    for old,new in (("2","off"),("typical","off"),("work.tx_chain_tb","work.tx_anchor"),("ps_data_sim","tx_anchor")):
        elab[elab.index(old)]=new
    rx.sim(work,"xelab",*elab)
    assert "remains a black box" not in (work/"xelab.stdout").read_text()
    (work/"run.tcl").write_text("run all\nquit\n")
    rx.sim(work,"xsim","tx_anchor","-tclbatch","run.tcl","-testplusarg","QUALIFY=2")
    log=(work/"xsim.stdout").read_text(); val,=rows(log,"TX_START")
    assert "Fatal:" not in log and val["lead"]==val["first"]-val["commit"]>32
    for name in ("xvhdl","xvlog","xelab","xsim"):
        shutil.copyfile(work/(name+".stdout"),out/(name+".stdout"))
    dump(out/"RECEIPT.json",dict(status="PASS",scope="real P3PDU(A) TX, N=2; observation stops on first DAC-valid",
          waveform_sha256=sha(grid),source={str(f):sha(f) for f in (src/"tx_buffer_top.v",src/"p3_event_bridge.sv",
          SUB/"src/rtl/p3pdu/TxUpsampleIFS_top.vhd",test)},tapped_bench_sha256=sha(bench),row=val,
          xsim_sha256=sha(out/"xsim.stdout")))
    print(val)

if __name__=="__main__":
    main()

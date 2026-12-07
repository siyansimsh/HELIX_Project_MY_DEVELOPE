"""Export a packed burst to a fresh V2-compatible directory."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
from helix_isac.capture.p3.packed_grid import Packed, SIZE, import_legacy, legacy_view, cached_window, bind
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('burst',type=Path);ap.add_argument('new_directory',type=Path)
    ap.add_argument('--engine',action='store_true',help='use the single-S4 boot_gate raw layout')
    args=ap.parse_args()
    args.new_directory.mkdir(parents=True,exist_ok=False)
    Packed(args.burst).export(args.new_directory,engine=args.engine)

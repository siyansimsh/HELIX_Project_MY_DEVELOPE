"""Read-only, per-image SHA qualification of the lab files under the subproject cwd."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

IMAGES = {
    "A": ("results/stage0_bitstream_001/boot/BOOT.bin",
          "14bfee9a3756a43de7907b22a36683b31d69c283c2bde7073ff435892272cba2"),
    "B": ("results/stage0b_bitstream_001/boot/BOOT.bin",
          "7a840debc28786ed6b396433c52d79bc6ad4b94ed0431283bf7fb0f10868d340"),
    "A1": ("results/lab_20261130_001/boot/BOOT_A1.bin",
           "c51b5ad57ed574485648854ace60d9d824907614fc2f45a44a8d59a6d000a868"),
}


def verify(image, alternate=None):
    source,expected=IMAGES[image]
    path=alternate or Path(source)
    h=hashlib.sha256()
    try:
        with path.open("rb") as f:
            for chunk in iter(lambda:f.read(1024*1024),b""):
                h.update(chunk)
        actual=h.hexdigest()
        return dict(image=image,path=str(path),expected=expected,actual=actual,match=actual==expected)
    except OSError as err:
        return dict(image=image,path=str(path),expected=expected,actual=None,match=False,error=repr(err))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("image",choices=IMAGES)
    ap.add_argument("--readback",type=Path,help="hash a mounted SD BOOT.bin")
    a=ap.parse_args()
    r=verify(a.image,a.readback)
    print(json.dumps(r))
    return 0 if r["match"] else 2


if __name__=="__main__":
    sys.exit(main())

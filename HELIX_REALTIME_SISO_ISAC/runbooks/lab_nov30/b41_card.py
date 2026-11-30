"""B4.1 operator procedure for the original November 30 FAT card."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
LIST = ROOT / "results/nov30_physical_Jr85Dj2x/SD_BEFORE.sha256"
IMAGE = ROOT / "results/lab_20261130_001/boot/BOOT_B41.bin"
BOOT = "97083f926d833b6ddb7a535c61ee08c5ebc212f0e72654033b8d5da7a0b41f71"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def state(folder):
    files = {}
    for path in folder.rglob("*"):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError(f"unexpected entry: {path}")
        if path.is_file():
            files[str(path.relative_to(folder))] = sha(path)
    return files


def require(test, message):
    if not test:
        raise ValueError(message)


def syncdir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def transact(action, m, session, uuid, before, check_mount):
    check_mount()
    require(not (session / f"{action}.json").exists(), "receipt already exists")
    backup = session / "sd_backup"
    after = {**before, "BOOT.bin": BOOT}
    if action == "put":
        require(sha(IMAGE) == BOOT and state(m) == before, "image/card baseline mismatch")
        shutil.copytree(m, backup)
        require(state(backup) == before, "backup verification failed")
        for name in before:
            with (backup / name).open("rb") as file:
                os.fsync(file.fileno())
        for directory in sorted((p for p in backup.rglob("*") if p.is_dir()), reverse=True):
            syncdir(directory)
        syncdir(backup)
        syncdir(session)
        source, pre, post = IMAGE, before, after
    else:
        put = json.loads((session / "put.json").read_text())
        require(put["uuid"] == uuid and put["readback"] == BOOT, "wrong session/card")
        require(state(backup) == before, "backup differs from original")
        source, pre, post = backup / "BOOT.bin", after, before
    check_mount()
    require(state(m) == pre, "card changed before write")
    # Use a new file on the same FAT volume. On error preserve the old BOOT and evidence.
    with tempfile.NamedTemporaryFile(prefix="b41-", suffix=".tmp", dir=m, delete=False) as tmp:
        with source.open("rb") as file:
            shutil.copyfileobj(file, tmp)
        tmp.flush()
        os.fsync(tmp.fileno())
    candidate = Path(tmp.name)
    require(sha(candidate) == post["BOOT.bin"], "temporary file verify failed")
    check_mount()
    os.replace(candidate, m / "BOOT.bin")
    syncdir(m)
    check_mount()
    actual = state(m)
    require(actual == post, "complete card readback failed")
    with (session / f"{action}.json").open("x") as receipt:
        json.dump(dict(action=action, uuid=uuid, readback=actual["BOOT.bin"], files=actual),
                  receipt, indent=2)
        receipt.flush()
        os.fsync(receipt.fileno())
    syncdir(session)
    print(f"{action}: verified {len(actual)} files, BOOT {actual['BOOT.bin']}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["put", "restore"])
    p.add_argument("mount", type=Path)
    p.add_argument("uuid")
    p.add_argument("session", type=Path)
    a = p.parse_args()
    m, session = a.mount.resolve(strict=True), a.session.resolve(strict=True)
    require(m != Path("/") and m != session and m not in session.parents and session not in m.parents
            and m.stat().st_dev != session.stat().st_dev, "card and backup must be separate volumes")
    def check_mount():
        out = subprocess.check_output(["findmnt", "-rn", "-o", "UUID,FSTYPE", "--mountpoint", str(m)],
                                      text=True).split()
        require(a.uuid == "15FA-1B2F" and out == [a.uuid, "vfat"], "wrong mountpoint, UUID or filesystem")
    require(sha(LIST) == "0420a5c70bf3504f975a8683b807e4b6970b25ec058a5433b440f8a321d171b4",
            "original manifest changed")
    before = {name.removeprefix("./"): digest for digest, name in
              (line.split("  ", 1) for line in LIST.read_text().splitlines())}
    require(len(before) == 12 and "BOOT.bin" in before, "incomplete baseline")
    transact(a.action, m, session, a.uuid, before, check_mount)


if __name__ == "__main__":
    main()

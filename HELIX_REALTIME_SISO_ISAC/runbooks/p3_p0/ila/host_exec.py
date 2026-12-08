"""Restore the pre-Vivado environment for one Host exec, preserving its PID and stdio."""
import os
import stat
import sys


def main():
    snapshot, executable, *args = sys.argv[1:]
    if not os.path.isabs(executable):
        raise ValueError("an absolute Host executable is required")
    fd = os.open(snapshot, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("a private, operator-owned environment snapshot is required")
        raw = stream.read()
    if not raw or raw[-1:] != b"\0":
        raise ValueError("incomplete env -0 snapshot")
    host = {}
    for item in raw[:-1].split(b"\0"):
        key, separator, value = item.partition(b"=")
        if not key or not separator:
            raise ValueError("malformed env -0 snapshot")
        if key.startswith((b"LD_", b"XILINX_", b"RDI_", b"_RDI_", b"BASH_FUNC_")) or key in {
                b"PYTHONHOME", b"PYTHONPATH", b"TCL_LIBRARY", b"TCLLIBPATH", b"TK_LIBRARY",
                b"BASH_ENV", b"ENV", b"P3_ILA_HOST_ENV"}:
            continue
        host[key] = value
    os.execve(executable, [executable, *args], host)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f"ILA Host environment: {exc}")

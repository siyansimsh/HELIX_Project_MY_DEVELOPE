"""A1/Direct-RF fixed lab vocabulary. No free-form commands."""
import struct

PFS = 0xB0030000
UDP = 0xB0000000
RFDC = 0xB00C0000
PRE = (0x53470101, 0x53470121)
ARMED = (0x53470107, 0x5347010F, 0x53470127, 0x5347012F)
REG = {
    "pfs1_id": (PFS, (0x31534650,)), "pfs1_version": (PFS+4, (0x10000,)),
    "pfs1_status": (PFS+8, (0,)), "pfs1_faults": (PFS+12, (0,)),
    "pfs1_nonce_lo": (PFS+16, (0,)), "pfs1_nonce_hi": (PFS+20, (0,)),
    "pfs1_masks": (PFS+24, (0,)), "pfs1_words": (PFS+28, (14,)),
    "pfs1_startup": (PFS+512, PRE), "pfs1_startup_armed": (PFS+512, ARMED),
    **{f"udp_{name}": (UDP+4*i, ()) for i, name in enumerate(("ip","gw","ifg","pkt"))},
    "rfdc_adc2_state": (RFDC+0x1c00c, ()), "rfdc_adc2_status": (RFDC+0x1c228, ()),
    "rfdc_dac0_state": (RFDC+0x400c, ()), "rfdc_dac0_status": (RFDC+0x4228, ()),
}
STATS = ("state","max_gap_us","toggles","last_startup","last_faults","fatal_reason",
         "hist_le11ms","hist_le12ms","hist_le15ms","hist_le20ms","hist_le33ms",
         "hist_le66p7ms","hist_gt66p7ms","arm_low_wait_us","pause_count","last_status",
         "fatal_detail_lo","timeout_cycles","outputs_startup")
COUNTS = {"wdArm":0,"wdStat":1,"wdPauseTest":1,"readReg":1,"enableRX":1,
          "changeRXsplit":1,"triggerRX":5,"loadSSB":1}


def encode(name, *args):
    if COUNTS.get(name) != len(args) or any(type(v) is not int for v in args):
        raise ValueError("unknown command, argument count or non-integer")
    valid = {
        "wdArm": lambda: True, "wdStat": lambda: 0 <= args[0] < len(STATS),
        "wdPauseTest": lambda: args[0] in (60,150),
        "readReg": lambda: any(args[0] == a for a, _ in REG.values()),
        "enableRX": lambda: args == (1,), "changeRXsplit": lambda: args[0] in (4,5),
        "triggerRX": lambda: args[0] in (65536,97440) and args[1:] == (0,0,0,1),
        "loadSSB": lambda: 32 <= args[0] <= 8192 and args[0] % 32 == 0,
    }
    if not valid[name]():
        raise ValueError(f"outside lab contract: {name} {args}")
    values = [f"0x{v:08X}" if name == "readReg" else str(v) for v in args]
    # cmd_manager.cpp uses a trailing space on commands with arguments, then one per
    # argument and a final space+LF. Its zero-argument initPlatform has no prefix space.
    payload = (name + (" " if args else "") + "".join(v+" " for v in values) + " \n").encode("ascii") + b"\0"
    if len(payload) > 64:
        raise ValueError("DMA command buffer limit")
    return payload


def word(raw):
    if len(raw) != 4:
        raise ValueError(f"expected four reply bytes, received {len(raw)}: {raw.hex()}")
    return struct.unpack("<I", raw)[0]

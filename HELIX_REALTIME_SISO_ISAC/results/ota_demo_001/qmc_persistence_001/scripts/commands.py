"""Count the text commands the Host sent to the board app (UDP dst port 10000) in a session pcap (read-only).

For each command word: count, first/last capture time; for writeReg/readReg the address histogram;
for setNCOfreq/setNyquistZone/setQMCsettings/initPlatform the full argument strings. Also marks each
command with the session it fell into (gap > 5 s between commands starts a new group), so the
per-session start sequence can be read. Ethernet little-endian pcap only.
"""
import argparse
import collections
import json
import struct
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('pcap', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    counts, first, last = collections.Counter(), {}, {}
    regs = collections.defaultdict(collections.Counter)
    full = collections.defaultdict(list)
    groups, prev = [], None
    with a.pcap.open('rb') as f:
        h = f.read(24)
        if h[:4] != bytes.fromhex('d4c3b2a1'):
            raise SystemExit('expected little-endian pcap')
        nano = False
        while rec := f.read(16):
            sec, frac, cap, length = struct.unpack('<IIII', rec)
            frame = f.read(cap)
            if len(frame) < 42 or frame[12:14] != b'\x08\x00' or frame[23] != 17:
                continue
            ihl = 4*(frame[14] & 15)
            sport, dport, ulen = struct.unpack_from('!HHH', frame, 14+ihl)
            if dport != 10000 or frame[30:34] != bytes([192, 168, 5, 128]):
                continue
            text = frame[14+ihl+8:14+ihl+ulen].split(b'\0')[0].decode('ascii', 'replace').strip()
            if not text or not text[0].isalpha():
                continue
            t = sec + frac/1e6
            word = text.split()[0]
            if prev is None or t - prev > 5:
                groups.append(dict(start=t, commands=collections.Counter(), first_commands=[]))
            prev = t
            g = groups[-1]
            g['commands'][word] += 1
            if len(g['first_commands']) < 40 and word not in ('readReg', 'triggerTX', 'enableRX'):
                g['first_commands'].append(text)
            counts[word] += 1
            first.setdefault(word, t)
            last[word] = t
            if word in ('writeReg', 'readReg') and len(text.split()) > 1:
                regs[word][text.split()[1]] += 1
            if word in ('setNCOfreq', 'setNyquistZone', 'setQMCsettings', 'initPlatform', 'setFreezeCal'):
                full[word].append(text)
    rfdc = lambda addr: addr.lower().startswith(('0xb00c', '0xb00d')) or addr.isdigit() and 0xB00C0000 <= int(addr) < 0xB00E0000
    out = dict(schema='QMC_PERSISTENCE_COMMANDS_V1', pcap=str(a.pcap), bytes=a.pcap.stat().st_size, commands=dict(counts),
               first_last_unix=dict((k, [first[k], last[k]]) for k in counts),
               rfdc_space_writes={k: v for k, v in regs['writeReg'].items() if rfdc(k)},
               write_addresses=dict(regs['writeReg'].most_common()),
               full=dict((k, collections.Counter(v).most_common()) for k, v in full.items()),
               groups=[dict(start=g['start'], commands=dict(g['commands']), first_commands=g['first_commands']) for g in groups])
    a.out.write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(dict(commands=out['commands'], rfdc_space_writes=out['rfdc_space_writes'], groups=len(groups),
                          full={k: v[:4] for k, v in out['full'].items()}), indent=1))


if __name__ == '__main__':
    main()

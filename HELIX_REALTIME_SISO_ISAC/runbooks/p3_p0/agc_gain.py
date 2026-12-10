"""Read or set the RX gain controls between OTA sessions, with readback (operator only).

Registers (results/agc_gain_survey_20261211_001/REPORT.md, rfdc_v11_1 xrfdc_hw.h):
  0xB0016000          AGC control: [31] enable, [14:0] Vref. Every session's preflight writes
                      0x80000320 again, so a Vref written here lasts only until the next session
                      starts; QMC (RFDC) is not touched by preflight or initPlatform and persists.
  0xB00DC244 / 248    ADC tile 2 DSA (raw 27 = 0x1B = 0 dB, the RFDC reset value); read only here
  0xB00DE000 + 0x400*b  ADC tile 2 digital block b (0..3), QMC registers at
                      +0xC8 UPDT [2:0] event source, +0xCC CFG [0] gain enable [1] phase enable,
                      +0xD0 offset (12 bit signed), +0xD4 gain (14 bit, 8192 = x1.0, factor =
                      code*2/16384), +0xD8 phase (12 bit signed)
  0xB00DFCB8          ADC tile 2 HSCOM update-dynamic (tile event; write 1)

QMC methods:
  app  the board app's own command "setQMCsettings 0 2 0 1 <gain>" (ADC, tile 2, block 0, gain on).
       The app lets the RFDC driver choose the digital blocks. Its command has no phase argument and
       leaves PhaseCorrectionFactor uninitialized; the driver range-checks it (+-26.5) even with phase
       disabled, so the command can be refused (no reply either way). After the command this tool
       compares every block, writes the phase register 0 on each changed block, fires the tile event,
       and reads back phase 0 and phase-enable 0. The app also forces offset -5.
  reg  writes CFG (gain on, phase off), PHASE 0, GAIN and UPDT=tile on the blocks given with --blocks,
       keeps the offset, and fires the tile event; use only blocks seen changing in an app receipt.
restore  writes back the 'before' QMC registers of a set receipt (and its AGC word) and fires the event.

QMC changes are refused unless --environment ota and --image P3PDUA or P3PDUA_A2 (gain capped at
0x7FF; P3PD/P3PDU invert the sign above x8). Any set is refused in conducted; read and restore are not.
DSA must read raw 27 on both converters before a write. Same UDP text commands as the native session
on port 10000: run it only when no session holds the port (bind fails otherwise).
"""
import argparse
import json
from pathlib import Path
import socket
import sys
import time

AGC = 0xB0016000
DSA = (0xB00DC244, 0xB00DC248)
DSA_RAW_0DB = 27
BLOCK0 = 0xB00DE000
UPDT, CFG, OFF, GAIN, PHASE = 0xC8, 0xCC, 0xD0, 0xD4, 0xD8
QMC_REGS = dict(updt=UPDT, cfg=CFG, offset=OFF, gain=GAIN, phase=PHASE)
TILE_EVENT = 0xB00C0000 + 0x16000 + 2*0x4000 + 0x1C00 + 0xB8
EVENT_TILE = 2
QMC_MAX = 16383 * 2.0 / 16384
IMAGES_WITH_CLAMP = ('P3PDUA', 'P3PDUA_A2')


def qaddr(block, reg):
    return BLOCK0 + 0x400*block + reg


def gain_code(g):
    return int(g * 16384 / 2.0)          # the driver's (u32)(factor * 2^14 / 2.0)


def s12(v):
    v &= 0xFFF
    return v - 4096 if v & 0x800 else v


def decode_qmc(r):
    return dict(gain_code=r['gain'] & 0x3FFF, gain=(r['gain'] & 0x3FFF)*2/16384, gain_enable=bool(r['cfg'] & 1),
                phase_enable=bool(r['cfg'] >> 1 & 1), phase_code=s12(r['phase']), offset=s12(r['offset']),
                event_source=r['updt'] & 7)


def decode_agc(v):
    return dict(word=f'0x{v:08X}', enable=bool(v >> 31 & 1), vref=v & 0x7FFF)


class Board:
    def __init__(self, host, board, port, timeout):
        self.log = []
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(timeout)
        self.sock.bind((host, port))
        self.sock.connect((board, port))

    def close(self):
        self.sock.close()

    def _send(self, text, **entry):
        self.sock.send(text.encode())
        self.log.append(dict(unix_ns=time.time_ns(), command=text.strip(), **entry))

    def read(self, address):
        self._send(f'readReg 0x{address:08X}  \n', op='read', address=f'0x{address:08X}')
        reply = self.sock.recv(65535)
        if len(reply) != 4:
            raise ValueError(f'0x{address:08X}: expected one response word')
        value = int.from_bytes(reply, 'little')
        self.log[-1]['value'] = f'0x{value:08X}'
        return value

    def write(self, address, value):
        # Same bytes as cmd_manager::writeReg: hex address, unsigned decimal value, "  \n".
        self._send(f'writeReg 0x{address:08X} {value}  \n', op='write', address=f'0x{address:08X}', value=f'0x{value:08X}')

    def qmc_command(self, gain):
        # Same bytes as cmd_manager::sendCmd with std::to_string arguments; the app sends no reply.
        self._send(f'setQMCsettings 0 2 0 1 {gain:.6f}  \n', op='app_command')


def snapshot(board, blocks):
    raw = dict(agc=board.read(AGC), dsa=[board.read(a) for a in DSA],
               qmc={b: {k: board.read(qaddr(b, o)) for k, o in QMC_REGS.items()} for b in blocks})
    return raw


def decoded(raw):
    return dict(agc=decode_agc(raw['agc']), dsa_raw=[v & 31 for v in raw['dsa']],
                dsa_attenuation_db=[DSA_RAW_0DB - (v & 31) for v in raw['dsa']],
                qmc={str(b): decode_qmc(r) for b, r in raw['qmc'].items()},
                qmc_registers={str(b): {k: f'0x{v:08X}' for k, v in r.items()} for b, r in raw['qmc'].items()})


def changed_blocks(before, after):
    return [b for b in before['qmc'] if before['qmc'][b] != after['qmc'][b]]


def zero_phase(board, blocks, reasons):
    """The app command cannot carry a phase; write 0 explicitly and confirm phase stays disabled."""
    for b in blocks:
        board.write(qaddr(b, PHASE), 0)
    board.write(TILE_EVENT, 1)
    for b in blocks:
        if s12(board.read(qaddr(b, PHASE))) != 0:
            reasons.append(f'block {b}: phase register is not 0 after the explicit write')
        if board.read(qaddr(b, CFG)) >> 1 & 1:
            reasons.append(f'block {b}: phase correction is enabled')


def check_qmc(after, blocks, code, reasons):
    for b in blocks:
        q = decode_qmc(after['qmc'][b])
        if q['gain_code'] != code or not q['gain_enable']:
            reasons.append(f'block {b}: gain code {q["gain_code"]} enable {q["gain_enable"]}, expected {code} enabled')
        if q['phase_enable'] or q['phase_code'] != 0:
            reasons.append(f'block {b}: phase enable {q["phase_enable"]} code {q["phase_code"]}, expected off and 0')


def run(a):
    out = a.output.resolve()
    if out.exists() or not out.parent.is_dir():
        raise SystemExit('output must be a new file in an existing directory')
    receipt = dict(schema='AGC_GAIN_CLI_V1', action=a.action, environment=a.environment, image=a.image,
                   board=f'{a.board}:{a.port}', started_ns=time.time_ns(), read_blocks=a.read_blocks,
                   notes=['A Vref written here is rewritten to 0x80000320 by the next session preflight.',
                          'QMC persists until it is restored or the board is power-cycled.'])
    reasons, verdict = [], 'INFO'
    restore_src = None
    if a.action == 'restore':
        restore_src = json.loads(a.restore_from.read_text())
        if restore_src.get('schema') != 'AGC_GAIN_CLI_V1' or restore_src.get('action') != 'set':
            raise SystemExit('--from must be an AGC_GAIN_CLI_V1 set receipt')
        receipt['restore_from'] = str(a.restore_from)
    board = Board(a.host, a.board, a.port, a.timeout)
    try:
        before = snapshot(board, a.read_blocks)
        receipt['before'] = decoded(before)
        receipt['before_raw'] = dict(agc=before['agc'], dsa=before['dsa'],
                                     qmc={str(b): r for b, r in before['qmc'].items()})
        if a.action == 'read':
            after = before
            if a.expect_qmc is not None:
                code = gain_code(a.expect_qmc)
                hit = [b for b in a.read_blocks if decode_qmc(before['qmc'][b])['gain_code'] == code
                       and before['qmc'][b]['cfg'] & 1]
                receipt['expected_qmc'] = dict(gain=a.expect_qmc, code=code, blocks_matching=hit)
                verdict = 'PASS' if hit else 'FAIL'
                if not hit:
                    reasons.append('no block carries the expected QMC gain')
            if a.expect_vref is not None:
                verdict = verdict if verdict != 'INFO' else 'PASS'
                if before['agc'] & 0x7FFF != a.expect_vref:
                    verdict = 'FAIL'; reasons.append('AGC Vref is not the expected value')
        elif a.action == 'set':
            verdict = 'PASS'
            if [v & 31 for v in before['dsa']] != [DSA_RAW_0DB]*2:
                raise RuntimeError('DSA is not raw 27 (0 dB) on both converters; nothing written')
            written = {}
            if a.vref is not None:
                word = (before['agc'] & 0x80000000) | 0x80000000 | a.vref
                board.write(AGC, word)
                written['agc'] = decode_agc(word)
                if board.read(AGC) != word:
                    reasons.append('AGC control word readback differs')
            if a.qmc_gain is not None:
                code = gain_code(a.qmc_gain)
                written['qmc'] = dict(gain=a.qmc_gain, code=code, method=a.method)
                if a.method == 'app':
                    board.qmc_command(a.qmc_gain)
                    time.sleep(a.settle)
                    mid = snapshot(board, a.read_blocks)
                    blocks = changed_blocks(before, mid) or [b for b in a.read_blocks
                                                             if decode_qmc(mid['qmc'][b])['gain_code'] == code
                                                             and mid['qmc'][b]['cfg'] & 1]
                    if not blocks:
                        reasons.append('the app command changed no QMC block (refused: the uninitialized phase '
                                       'argument may be outside +-26.5, or the tile/block is wrong)')
                    written['qmc']['app_changed_blocks'] = blocks
                else:
                    blocks = a.blocks
                    for b in blocks:
                        cfg = before['qmc'][b]['cfg'] if b in before['qmc'] else board.read(qaddr(b, CFG))
                        board.write(qaddr(b, CFG), (cfg & ~3) | 1)
                        board.write(qaddr(b, PHASE), 0)
                        board.write(qaddr(b, GAIN), code)
                        board.write(qaddr(b, UPDT), EVENT_TILE)
                    board.write(TILE_EVENT, 1)
                if blocks:
                    zero_phase(board, blocks, reasons)
                receipt['qmc_blocks'] = blocks
                after = snapshot(board, sorted(set(a.read_blocks) | set(blocks)))
                if blocks:
                    check_qmc(after, blocks, code, reasons)
            else:
                after = snapshot(board, a.read_blocks)
            receipt['written'] = written
            if reasons:
                verdict = 'FAIL'
        else:  # restore
            verdict = 'PASS'
            src = restore_src
            blocks = [int(b) for b in src.get('qmc_blocks', [])]
            raw = src['before_raw']
            for b in blocks:
                r = raw['qmc'][str(b)]
                for k in ('cfg', 'phase', 'offset', 'gain', 'updt'):
                    board.write(qaddr(b, QMC_REGS[k]), r[k])
            if blocks:
                board.write(TILE_EVENT, 1)
            if (src.get('written') or {}).get('agc'):
                board.write(AGC, raw['agc'])
            after = snapshot(board, sorted(set(a.read_blocks) | set(blocks)))
            for b in blocks:
                for k in ('cfg', 'phase', 'offset', 'gain', 'updt'):
                    if after['qmc'][b][k] != raw['qmc'][str(b)][k]:
                        reasons.append(f'block {b} {k} 0x{after["qmc"][b][k]:08X} != saved 0x{raw["qmc"][str(b)][k]:08X}')
            if (src.get('written') or {}).get('agc') and after['agc'] != raw['agc']:
                reasons.append('AGC control word was not restored')
            receipt['restored_blocks'] = blocks
            if reasons:
                verdict = 'FAIL'
        receipt['after'] = decoded(after)
        receipt['after_raw'] = dict(agc=after['agc'], dsa=after['dsa'], qmc={str(b): r for b, r in after['qmc'].items()})
    except (RuntimeError, ValueError, socket.timeout) as e:
        verdict = 'FAIL'
        reasons.append(f'{type(e).__name__}: {e}')
    finally:
        board.close()
    receipt.update(verdict=verdict, reasons=reasons, transactions=board.log, finished_ns=time.time_ns())
    with out.open('x') as f:
        json.dump(receipt, f, indent=2)
        f.write('\n')
    return receipt


def blocks_arg(text):
    v = sorted({int(x) for x in text.split(',')})
    if not v or any(b not in range(4) for b in v):
        raise argparse.ArgumentTypeError('blocks are 0..3, comma separated')
    return v


def parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('action', choices=('read', 'set', 'restore'))
    p.add_argument('--environment', choices=('ota', 'conducted'), required=True)
    p.add_argument('--image', choices=('P3PD', 'P3PDU', 'P3PDUA', 'P3PDUA_A2'), required=True,
                   help='the BOOT image on the card (from the boot gate)')
    p.add_argument('--qmc-gain', type=float, help=f'set: QMC gain factor, 1.0 to {QMC_MAX:.5f}')
    p.add_argument('--vref', type=int, help='set: AGC Vref 1..32767 (lasts until the next session preflight)')
    p.add_argument('--method', choices=('app', 'reg'), default='app')
    p.add_argument('--blocks', type=blocks_arg, help='reg method: digital blocks to write')
    p.add_argument('--from', dest='restore_from', type=Path, help='restore: the set receipt to undo')
    p.add_argument('--expect-qmc', type=float, help='read: verdict on this QMC gain')
    p.add_argument('--expect-vref', type=int, help='read: verdict on this Vref')
    p.add_argument('--read-blocks', type=blocks_arg, default=[0, 1, 2, 3])
    p.add_argument('--output', type=Path, required=True, help='new receipt JSON')
    p.add_argument('--host', default='192.168.5.1')
    p.add_argument('--board', default='192.168.5.128')
    p.add_argument('--port', type=int, default=10000)
    p.add_argument('--timeout', type=float, default=2.0)
    p.add_argument('--settle', type=float, default=0.05, help='app method: wait after the command')
    return p


def main(argv=None):
    p = parser()
    a = p.parse_args(argv)
    if a.action == 'set':
        if a.environment != 'ota':
            p.error('set is refused in conducted (QMC and Vref changes are OTA only)')
        if a.qmc_gain is None and a.vref is None:
            p.error('set needs --qmc-gain and/or --vref')
        if a.qmc_gain is not None:
            if a.image not in IMAGES_WITH_CLAMP:
                p.error('QMC changes need an image with the 0x7FF gain clamp (P3PDUA, P3PDUA_A2)')
            if not 1.0 <= a.qmc_gain <= QMC_MAX:
                p.error(f'--qmc-gain must be within 1.0..{QMC_MAX:.5f}')
            if (a.method == 'reg') != (a.blocks is not None):
                p.error('--blocks goes with --method reg and is required there')
        if a.vref is not None and not 1 <= a.vref <= 0x7FFF:
            p.error('--vref must be 1..32767')
    elif a.qmc_gain is not None or a.vref is not None or a.blocks is not None:
        p.error('--qmc-gain/--vref/--blocks are for set')
    if (a.action == 'restore') != (a.restore_from is not None):
        p.error('restore needs --from and only restore takes it')
    if a.action != 'read' and (a.expect_qmc is not None or a.expect_vref is not None):
        p.error('--expect-* are for read')
    r = run(a)
    print(r['verdict'], json.dumps(dict(agc=r['after']['agc'], dsa=r['after']['dsa_raw'],
                                        qmc={b: (q['gain'], q['gain_enable'], q['phase_enable'])
                                             for b, q in r['after']['qmc'].items()}) if 'after' in r else {}),
          *r['reasons'], flush=True)
    return 1 if r['verdict'] == 'FAIL' else 0


if __name__ == '__main__':
    sys.exit(main())

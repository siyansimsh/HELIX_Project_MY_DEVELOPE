"""p3-session authorize for --schedule joint: the RF authorization records P3_JOINT_V1.

scripts/p3-session is not changed. This file reads it, checks its SHA-256 (PIN), applies the exact text
edits below and runs the result in this process with the original file name (so its project paths,
results_path, K1 / boot gate / day-recorder checks and the written schema stay those of p3-session).

Edits, active only with --joint (demo_prep_005/demo.py passes it for --schedule joint only; --schedule
tdm calls scripts/p3-session itself, with its original questions):
  * argument --joint;
  * identity 'joint' = {schema P3_JOINT_V1, tbs_per_burst 1, replays = SENSE_N}, written into RF_AUTH.json;
    native_joint2 refuses a config whose joint block differs (JOINT_AUTH_MISMATCH);
  * the finite_replay and terminal_renewal questions use the text of
    results/joint_v1_impl_20261223_001/BOARD_AUTH_DRAFT.md section 2 (numbers from the actual bounds).
Usage: same arguments as `p3-session authorize`, plus --joint."""
import hashlib
from pathlib import Path
import sys

SUB = Path(__file__).resolve().parents[2]
SOURCE = SUB / 'scripts/p3-session'
PIN = '2edde8c190cfcc2d5885537dab6ebfb56ad11cf538949bcdd409a25a6a867188'
SCHEMA = 'P3_JOINT_V1'


def finite_replay(bursts, copies, comms, grids, seconds, wiring):
    return (f'整場最多 {bursts} 個 burst（每個 {copies} grids）。每個 JOINT burst 只上傳一個相機 TB 的一個 grid，'
            f'同一個 TB 在一個 burst 內重播 {copies} 次，計 1 SENSE＋1 COMM＋{copies} grids；'
            f'沒有新 JPEG 時改發 frame101 SENSE（{copies} grids）。'
            f'本段上限 {bursts} SENSE、{comms} COMM、合計 {grids:,} grids（joint 實際最多 {bursts*copies:,}），'
            f'{seconds} 秒，{wiring}')


def terminal_renewal(seconds, extension, copies):
    return (f'此段 {seconds} 秒；每次只在終端另答 yes 才延長 {extension} 秒，'
            f'每段續期另加最多 {extension} SENSE、{extension} COMM、{extension*(copies+2):,} grids'
            f'（joint 每段實際最多 {extension} 個 burst × {copies} ＝ {extension*copies:,} grids；'
            f'同一個 TB 在一個 burst 內重播 {copies} 次）')


EDITS = [
    ("s.add_argument('--demo-extension-seconds', type=int, help='continuous demo, terminal-only V3 renewal')\n",
     "s.add_argument('--demo-extension-seconds', type=int, help='continuous demo, terminal-only V3 renewal')\n"
     "s.add_argument('--joint', action='store_true', help='Joint V1 grant (demo_prep_005/joint_authorize.py)')\n"),
    ('                                    f"{a.max_seconds} 秒，{wiring}")\n',
     '                                    f"{a.max_seconds} 秒，{wiring}")\n'
     '        if getattr(a, "joint", False):\n'
     '            identity["joint"] = dict(schema=JOINT_SCHEMA, tbs_per_burst=1, replays=demo[2])\n'
     '            prompts["finite_replay"] = joint_finite_replay(demo[0], demo[2], demo[1], a.max_grids, a.max_seconds, wiring)\n'),
    ("                                      f'每段續期另加最多 {extension} SENSE、{extension} COMM、{extension*(demo[2]+2)} grids')\n",
     "                                      f'每段續期另加最多 {extension} SENSE、{extension} COMM、{extension*(demo[2]+2)} grids')\n"
     "        if getattr(a, 'joint', False):\n"
     "            prompts['terminal_renewal'] = joint_terminal_renewal(a.max_seconds, extension, demo[2])\n"),
]


def source():
    text = SOURCE.read_bytes()
    if hashlib.sha256(text).hexdigest() != PIN:
        raise SystemExit('scripts/p3-session differs from the pinned version')
    text = text.decode()
    for old, new in EDITS:
        if text.count(old) != 1:
            raise SystemExit(f'p3-session anchor not unique: {old[:60]!r}')
        text = text.replace(old, new)
    return text


def main(argv):
    if argv[:1] != ['authorize']:
        raise SystemExit('joint_authorize.py supports only: authorize ...')
    if '--joint' in argv and '--demo-bounds' not in argv:
        raise SystemExit('--joint needs --demo-bounds')
    scope = dict(__name__='p3_session_joint', __file__=str(SOURCE), JOINT_SCHEMA=SCHEMA,
                 joint_finite_replay=finite_replay, joint_terminal_renewal=terminal_renewal)
    exec(compile(source(), str(SOURCE), 'exec'), scope)
    a = scope['p'].parse_args(argv)
    a.fn(a)


if __name__ == '__main__':
    main(sys.argv[1:])

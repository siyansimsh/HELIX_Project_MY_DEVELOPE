#!/usr/bin/env python3
"""Timestamped UART logger for the Stage 0 / 0b lab (standard library only; replaces picocom for logging).

  log      --dev /dev/ttyUSB<n> --out <file.tsv> [--baud 115200]   read-only; Ctrl-C to stop
  analyze  <file.tsv>                                               print and save the boot timing summary

Each line is stored as: t_first_byte (monotonic s), t_newline (monotonic s), wall-clock ISO time, text.
The tool never writes to the serial port. Host timestamps include USB-UART buffering (an FTDI latency timer
is typically up to 16 ms), so all deltas carry roughly +/-16 ms of uncertainty; that is far below the
expected ~60 ms FSBL-to-config_gpio gap and the ~4.3 ms F2 qualification it is compared with.
"""
import argparse, json, os, sys, termios, time
from datetime import datetime, timezone

BAUD = {9600: termios.B9600, 57600: termios.B57600, 115200: termios.B115200}
MARKERS = [  # (key, substring) in boot order
    ('fsbl_first', 'First Stage Boot Loader'),
    ('lmk_start', 'Set config from ID on LMK'),
    ('rfdc_tile2', 'Tile 2 is active'),
    ('gpio_init', 'Initializing GPIO Driver'),
    ('gpio_done', 'GPIO Driver initialized'),
]
F2_WINDOW_MS = 4.3   # last F2 qualification (HPM1) completes ~4.3 ms after the final FSBL PL-reset rise


def open_raw(dev, baud):
    fd = os.open(dev, os.O_RDONLY | os.O_NOCTTY)
    a = termios.tcgetattr(fd)
    a[0] = 0                                   # iflag
    a[1] = 0                                   # oflag
    a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    a[3] = 0                                   # lflag: raw
    a[4] = a[5] = BAUD[baud]
    a[6][termios.VMIN] = 1
    a[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, a)
    return fd


def log(dev, out, baud):
    fd = open_raw(dev, baud)
    if os.path.exists(out):
        sys.exit(f'refuse overwrite: {out}')
    buf, t_first = b'', None
    print(f'logging {dev} @ {baud} -> {out} (Ctrl-C to stop)', file=sys.stderr)
    with open(out, 'w', buffering=1) as f:
        f.write('t_first_byte_s\tt_newline_s\twall\ttext\n')
        try:
            while True:
                chunk = os.read(fd, 4096)
                now = time.monotonic()
                for b in chunk:
                    if t_first is None:
                        t_first = now
                    if b == 0x0A:
                        text = buf.decode('utf-8', 'replace').rstrip('\r')
                        wall = datetime.now(timezone.utc).astimezone().isoformat()
                        f.write(f'{t_first:.6f}\t{now:.6f}\t{wall}\t{text}\n')
                        sys.stdout.write(text + '\n'); sys.stdout.flush()
                        buf, t_first = b'', None
                    else:
                        buf += bytes([b])
        except KeyboardInterrupt:
            pass
        finally:
            if buf:
                f.write(f'{t_first:.6f}\t{time.monotonic():.6f}\t-\t{buf.decode("utf-8", "replace")}\t[partial]\n')
            os.close(fd)


def analyze(path):
    rows = []
    with open(path) as f:
        next(f)
        for line in f:
            p = line.rstrip('\n').split('\t', 3)
            if len(p) == 4:
                rows.append((float(p[0]), float(p[1]), p[3]))
    found = {}
    for key, sub in MARKERS:
        for t0, t1, text in rows:
            if sub in text:
                found[key] = (t0, text)
                break
    # Ordering facts: the FSBL loads the bitstream partition and pulses the PL reset, then loads the application
    # partition and hands off. Every application byte is therefore later than the pulse, so
    #   strict lower bound (pulse -> config_gpio) = t(gpio_init) - t(first application byte)
    # where the first application byte is the start of the empty lines main() prints before the LMK message.
    # The last non-empty line before the application is only an estimate (the FSBL may print before or after
    # the pulse), reported separately and not used for the verdict.
    lmk = found.get('lmk_start', (None,))[0]
    app_first = lmk
    if lmk is not None:
        idx = [i for i, r in enumerate(rows) if r[0] == lmk][0]
        j = idx - 1
        while j >= 0 and rows[j][2].strip() == '':
            app_first = rows[j][0]; j -= 1
    fsbl_last = max((t0 for t0, _, text in rows if lmk is not None and t0 < (app_first or lmk) and text.strip()), default=None)
    res = {'file': path, 'markers': {k: {'t_s': v[0], 'text': v[1]} for k, v in found.items()},
           'app_first_byte_t_s': app_first, 'fsbl_last_nonempty_t_s': fsbl_last,
           'f2_window_ms': F2_WINDOW_MS, 'uncertainty_ms': 16}
    def d(a, b):
        return None if a is None or b is None else round((a - b) * 1000.0, 1)
    gpio = found.get('gpio_init', (None,))[0]
    res['ms_fsbl_first_to_gpio_init'] = d(gpio, found.get('fsbl_first', (None,))[0])
    res['ms_strict_lower_bound_pl_reset_to_gpio_init'] = d(gpio, app_first)
    res['ms_estimate_fsbl_last_to_gpio_init'] = d(gpio, fsbl_last)
    lb = res['ms_strict_lower_bound_pl_reset_to_gpio_init']
    res['margin_ratio_vs_f2_window'] = None if lb is None else round((lb - 16) / F2_WINDOW_MS, 1)
    res['verdict'] = ('MISSING_MARKERS' if lb is None else
                      ('OK_MARGIN' if lb - 16 >= 2 * F2_WINDOW_MS else 'LOW_MARGIN_REPORT'))
    out = path + '.timing.json'
    with open(out, 'w') as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    l = sub.add_parser('log'); l.add_argument('--dev', required=True); l.add_argument('--out', required=True)
    l.add_argument('--baud', type=int, default=115200, choices=sorted(BAUD))
    a = sub.add_parser('analyze'); a.add_argument('file')
    args = ap.parse_args()
    if args.cmd == 'log':
        log(args.dev, args.out, args.baud)
    else:
        analyze(args.file)


if __name__ == '__main__':
    main()

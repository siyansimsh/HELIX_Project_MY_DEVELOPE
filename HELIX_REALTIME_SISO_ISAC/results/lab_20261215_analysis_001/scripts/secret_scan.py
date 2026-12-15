"""Secret scan for files about to be committed or pushed (read-only).

Added 2026-12-15 after 27 ingress/CREDENTIALS.json (session Bearer tokens) were committed
in 426856390d: the earlier scan only looked at file contents and missed them by name.

Three rule groups:
  1. File names that must never be committed: CREDENTIALS.json, RF_AUTH.json[.*],
     anything under phone_serve/, TLS/private-key/keystore files, .env, *.lic.
  2. Content patterns: private keys, Bearer tokens, token/secret/password key-value pairs,
     Tailscale auth keys, GitHub/AWS/Slack tokens, e-mail addresses.
  3. Known tokens: every token-shaped string value (20+ URL-safe characters, not hex) in any
     CREDENTIALS.json under --token-root must not appear in any scanned file.

Input, one of:
  --list FILE [FILE...]   whitelist files, one repo-relative path per line (working tree)
  --range A..B            files added or modified between two commits (contents of B)
Run from anywhere inside the repository. Exit 0 = clean, 1 = findings, 2 = usage error,
3 = NOT_SCANNED.

Fail-closed (added 2026-12-15 after a file was passed to --list instead of a path list: every
line was taken as a missing path, 82 "files" and 0 bytes were scanned, and the verdict was CLEAN).
The verdict is NOT_SCANNED, never CLEAN, when any of these holds:
  no file was scanned; the scanned files total 0 bytes; a --list entry is not a regular file
  (or a --range path has no blob in B); no known token was collected from --token-root.
NOT_SCANNED is printed on stderr with the reasons. Findings that were seen are still reported.

  python3 -I secret_scan.py --range origin/BRANCH..HEAD --report OUT.json
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

NAME_RULES = [
    ('credentials_json', re.compile(r'(^|/)CREDENTIALS\.json$')),
    ('rf_auth', re.compile(r'(^|/)RF_AUTH\.json(\..*)?$')),
    ('phone_serve', re.compile(r'(^|/)phone_serve/')),
    ('tls_state', re.compile(r'(^|/)state/tls/')),
    ('key_material', re.compile(r'\.(pem|key|p12|pfx|jks|keystore)$|(^|/)id_(rsa|ed25519|ecdsa)[^/]*$')),
    ('dotenv', re.compile(r'(^|/)\.env(\..*)?$')),
    ('license', re.compile(r'\.lic$')),
]
CONTENT_RULES = [
    ('private_key', re.compile(rb'-----BEGIN [A-Z ]*PRIVATE KEY-----')),
    ('bearer', re.compile(rb'Bearer\s+[A-Za-z0-9._~+/=-]{16,}')),
    ('token_kv', re.compile(rb'"?(token|secret|password|passwd|api_key|apikey|auth_key)"?\s*[:=]\s*"[^"\s]{16,}"',
                            re.I)),
    ('tailscale_key', re.compile(rb'tskey-[A-Za-z0-9-]{10,}')),
    ('github_token', re.compile(rb'\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})')),
    ('aws_key', re.compile(rb'\bAKIA[0-9A-Z]{16}\b')),
    ('slack_token', re.compile(rb'\bxox[abprs]-[A-Za-z0-9-]{10,}')),
    ('email', re.compile(rb'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')),
]
EMAIL_ALLOW = {b'noreply@anthropic.com'}
TOKEN_SHAPE = re.compile(r'[A-Za-z0-9_-]{20,}')  # token_urlsafe; 43 chars for the session tokens
HEX = re.compile(r'[0-9a-f]+')
INFO_RULES = [('tailnet_host', re.compile(rb'[a-z0-9-]+\.tail[0-9a-f]+\.ts\.net'))]


def git(*args, **kw):
    return subprocess.run(['git', *args], check=True, capture_output=True, **kw).stdout


def known_tokens(roots):
    tokens = set()
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            for name in filenames:
                # RF_AUTH.json holds grant records (hashes, paths, run ids), not secrets.
                if name != 'CREDENTIALS.json':
                    continue
                try:
                    data = json.load(open(os.path.join(dirpath, name)))
                except (OSError, ValueError):
                    continue
                stack = [data]
                while stack:
                    v = stack.pop()
                    if isinstance(v, dict):
                        stack.extend(v.values())
                    elif isinstance(v, list):
                        stack.extend(v)
                    elif isinstance(v, str) and TOKEN_SHAPE.fullmatch(v) and not HEX.fullmatch(v):
                        tokens.add(v.encode())
    return tokens


def contents_from_range(rev_range):
    a, b = rev_range.split('..')
    paths = git('diff', '--name-only', '--diff-filter=AMR', '-z', a, b).decode().split('\0')
    paths = [p for p in paths if p]
    proc = subprocess.Popen(['git', 'cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    for p in paths:
        proc.stdin.write(f'{b}:{p}\n'.encode())
        proc.stdin.flush()
        header = proc.stdout.readline().split()
        if header[-1] == b'missing':
            yield p, None
            continue
        size = int(header[2])
        data = proc.stdout.read(size)
        proc.stdout.read(1)
        yield p, data
    proc.stdin.close()
    proc.wait()


def contents_from_lists(lists, top):
    for lst in lists:
        for line in open(lst):
            p = line.strip()
            if not p:
                continue
            f = top / p
            yield p, f.read_bytes() if f.is_file() else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument('--list', nargs='+')
    src.add_argument('--range')
    ap.add_argument('--token-root', action='append', default=None,
                    help='where to collect known tokens (default: HELIX_REALTIME_SISO_ISAC/results)')
    ap.add_argument('--report', help='write the JSON report here (must not exist)')
    a = ap.parse_args()
    top = Path(git('rev-parse', '--show-toplevel').decode().strip())
    roots = a.token_root or [str(top / 'HELIX_REALTIME_SISO_ISAC/results')]
    tokens = known_tokens(roots)
    findings, info = [], {}
    files = total = 0
    missing = []
    items = contents_from_range(a.range) if a.range else contents_from_lists(a.list, top)
    for path, data in items:
        if data is None:
            missing.append(path)
            continue
        files += 1
        total += len(data)
        for rule, rx in NAME_RULES:
            if rx.search(path):
                findings.append(dict(path=path, rule=rule))
        for rule, rx in CONTENT_RULES:
            hits = {m.group(0) for m in rx.finditer(data)}
            if rule == 'email':
                # Random bytes in images match the pattern; e-mail is checked in text files only.
                hits = set() if b'\0' in data[:8192] else hits - EMAIL_ALLOW
            if hits:
                findings.append(dict(path=path, rule=rule, count=len(hits)))
        if tokens and any(t in data for t in tokens):
            findings.append(dict(path=path, rule='known_token'))
        for rule, rx in INFO_RULES:
            if rx.search(data):
                info.setdefault(rule, []).append(path)
    not_scanned = []
    if files == 0:
        not_scanned.append('no file scanned')
    if total == 0:
        not_scanned.append('0 bytes scanned')
    if missing:
        not_scanned.append(f'{len(missing)} listed path(s) not found, e.g. {missing[0]!r}'
                           + ('' if a.range else ' (--list takes files of paths, one per line)'))
    if not tokens:
        not_scanned.append('no known token collected from ' + ', '.join(roots))
    verdict = 'NOT_SCANNED' if not_scanned else 'CLEAN' if not findings else 'FINDINGS'
    report = dict(source=a.range or a.list, files=files, bytes=total, missing=missing,
                  known_tokens=len(tokens), token_roots=roots, findings=findings,
                  info={k: dict(count=len(v), paths=v) for k, v in info.items()},
                  not_scanned=not_scanned, verdict=verdict)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if a.report:
        with open(a.report, 'x') as f:
            f.write(text + '\n')
    summary = {k: report[k] for k in ('files', 'bytes', 'known_tokens', 'verdict')}
    summary['missing'] = len(missing)
    summary['findings_by_rule'] = {}
    for f in findings:
        summary['findings_by_rule'][f['rule']] = summary['findings_by_rule'].get(f['rule'], 0) + 1
    summary['info'] = {k: v['count'] for k, v in report['info'].items()}
    print(json.dumps(summary, ensure_ascii=False))
    if not_scanned:
        print('NOT_SCANNED: ' + '; '.join(not_scanned), file=sys.stderr)
        return 3
    return 0 if not findings else 1


if __name__ == '__main__':
    sys.exit(main())

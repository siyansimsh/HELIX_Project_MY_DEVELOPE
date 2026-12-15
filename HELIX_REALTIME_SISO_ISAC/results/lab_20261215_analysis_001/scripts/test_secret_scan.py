"""Tests for secret_scan.py, run in a throwaway git repository (no network, no repo writes).

  TMPDIR=<scratch> python3 -I -B test_secret_scan.py

Each case runs secret_scan.py as a subprocess inside the temporary repository and checks the
exit code, the printed verdict and, for NOT_SCANNED, the stderr line. The temporary repository
mirrors the real layout: known tokens come from HELIX_REALTIME_SISO_ISAC/results/**/CREDENTIALS.json.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SCAN = Path(__file__).resolve().with_name('secret_scan.py')
TOKEN = 'Zq3' + 'x' * 37 + '9Ab'  # token-shaped (43 URL-safe chars, not hex)
# The address is split so this file does not trip the scanner's own e-mail rule.
GIT = ['git', '-c', 'user.name=test', '-c', 'user.email=test' + '@example.invalid', '-c', 'commit.gpgsign=false']


def git(repo, *args):
    return subprocess.run([*GIT, *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def scan(repo, *args):
    p = subprocess.run([sys.executable, '-I', '-B', str(SCAN), *args], cwd=repo, capture_output=True, text=True)
    summary = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else None
    return p.returncode, summary, p.stderr


def make_repo(tmp, with_token=True):
    repo = Path(tmp) / 'repo'
    repo.mkdir()
    git(repo, 'init', '-q')
    res = repo / 'HELIX_REALTIME_SISO_ISAC/results'
    (res / 'run_a').mkdir(parents=True)
    if with_token:
        cred = repo / 'HELIX_REALTIME_SISO_ISAC/state_creds/CREDENTIALS.json'
        cred.parent.mkdir(parents=True)
        cred.write_text(json.dumps({'token': TOKEN}))
    (res / 'run_a/REPORT.md').write_text('# report\nplain text\n')
    (res / 'run_a/empty.txt').write_text('')
    git(repo, 'add', 'HELIX_REALTIME_SISO_ISAC/results/run_a')
    git(repo, 'commit', '-q', '-m', 'base')
    return repo


def write(path, text):
    path.write_text(text)
    return str(path)


def main():
    failures = []

    def check(name, got, want_rc, want_verdict, stderr_has=None):
        rc, summary, err = got
        ok = rc == want_rc and summary is not None and summary['verdict'] == want_verdict
        if stderr_has is not None:
            ok = ok and stderr_has in err
        print(('PASS' if ok else 'FAIL'), name, 'rc', rc, 'verdict', summary and summary['verdict'],
              ('stderr ' + err.strip()) if err.strip() else '')
        if not ok:
            failures.append(name)

    with tempfile.TemporaryDirectory() as tmp:
        repo = make_repo(tmp)
        token_root = str(repo / 'HELIX_REALTIME_SISO_ISAC/state_creds')
        lists = Path(tmp) / 'lists'
        lists.mkdir()
        good = write(lists / 'good.txt', 'HELIX_REALTIME_SISO_ISAC/results/run_a/REPORT.md\n')
        check('list_clean', scan(repo, '--list', good, '--token-root', token_root), 0, 'CLEAN')

        # The 12/15 mistake: a document passed to --list, so each of its lines is taken as a path.
        doc = write(lists / 'CLAUDE.md', '# rules\n- do not push\n- keep receipts\n')
        check('list_given_a_document', scan(repo, '--list', doc, '--token-root', token_root),
              3, 'NOT_SCANNED', 'not found')

        mixed = write(lists / 'mixed.txt', 'HELIX_REALTIME_SISO_ISAC/results/run_a/REPORT.md\nno/such/file.txt\n')
        check('list_one_missing_path', scan(repo, '--list', mixed, '--token-root', token_root),
              3, 'NOT_SCANNED', "no/such/file.txt")

        empty_list = write(lists / 'empty.txt', '\n')
        check('list_empty', scan(repo, '--list', empty_list, '--token-root', token_root),
              3, 'NOT_SCANNED', 'no file scanned')

        zero = write(lists / 'zero.txt', 'HELIX_REALTIME_SISO_ISAC/results/run_a/empty.txt\n')
        check('list_zero_bytes', scan(repo, '--list', zero, '--token-root', token_root),
              3, 'NOT_SCANNED', '0 bytes scanned')

        check('range_empty', scan(repo, '--range', 'HEAD..HEAD', '--token-root', token_root),
              3, 'NOT_SCANNED', 'no file scanned')

        no_tokens = Path(tmp) / 'no_tokens'
        no_tokens.mkdir()
        check('no_known_tokens', scan(repo, '--list', good, '--token-root', str(no_tokens)),
              3, 'NOT_SCANNED', 'no known token')

        base = git(repo, 'rev-parse', 'HEAD')
        res = repo / 'HELIX_REALTIME_SISO_ISAC/results'
        (res / 'run_a/NOTES.md').write_text('more text\n')
        git(repo, 'add', 'HELIX_REALTIME_SISO_ISAC/results/run_a/NOTES.md')
        git(repo, 'commit', '-q', '-m', 'notes')
        check('range_clean', scan(repo, '--range', f'{base}..HEAD', '--token-root', token_root), 0, 'CLEAN')

        mid = git(repo, 'rev-parse', 'HEAD')
        (res / 'run_a/ingress').mkdir()
        (res / 'run_a/ingress/CREDENTIALS.json').write_text('{"note": "x"}\n')
        (res / 'run_a/leak.txt').write_text('copied ' + TOKEN + '\n')
        git(repo, 'add', '-f', 'HELIX_REALTIME_SISO_ISAC/results/run_a/ingress/CREDENTIALS.json',
            'HELIX_REALTIME_SISO_ISAC/results/run_a/leak.txt')
        git(repo, 'commit', '-q', '-m', 'leak')
        rc, summary, err = scan(repo, '--range', f'{mid}..HEAD', '--token-root', token_root)
        check('range_findings', (rc, summary, err), 1, 'FINDINGS')
        rules = (summary or {}).get('findings_by_rule', {})
        if not (rules.get('credentials_json') == 1 and rules.get('known_token') == 1):
            print('FAIL range_findings_rules', rules)
            failures.append('range_findings_rules')
        else:
            print('PASS range_findings_rules', rules)

        report = Path(tmp) / 'report.json'
        rc, summary, err = scan(repo, '--list', doc, '--token-root', token_root, '--report', str(report))
        data = json.loads(report.read_text())
        ok = rc == 3 and data['verdict'] == 'NOT_SCANNED' and data['not_scanned'] and data['missing']
        print(('PASS' if ok else 'FAIL'), 'report_records_not_scanned', data['verdict'], data['not_scanned'])
        if not ok:
            failures.append('report_records_not_scanned')

    print('RESULT', 'FAIL ' + ', '.join(failures) if failures else 'PASS')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())

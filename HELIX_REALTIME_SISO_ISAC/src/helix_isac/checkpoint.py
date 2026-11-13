"""Recoverable generations. CHECKPOINT.json is committed last under flock."""
from __future__ import annotations
from datetime import datetime
import fcntl
from pathlib import Path
import subprocess
import uuid
from zoneinfo import ZoneInfo
from .storage import PROJECT, REPO, atomic_bytes, atomic_json, descriptor, load, sha256


def git(*args: str) -> str:
    return subprocess.check_output(['git', '-C', str(REPO), *args], text=True)


def source_identity() -> dict:
    paths = [*PROJECT.glob('src/**/*.py'), *PROJECT.glob('src/**/*.m'), *PROJECT.glob('src/**/*.cpp'),
             *PROJECT.glob('src/**/*.hpp'), *PROJECT.glob('src/**/*.c'), *PROJECT.glob('src/**/*.h'),
             *PROJECT.glob('web/*'), *PROJECT.glob('scripts/*'),
             *PROJECT.glob('tests/*.py'), *PROJECT.glob('tests/**/*.cpp'),
             *PROJECT.glob('tests/**/*.c'), *PROJECT.glob('tests/**/*.h')]
    for extension in ('sv','v','vhd','tcl'):
        paths.extend(PROJECT.glob('src/**/*.'+extension));paths.extend(PROJECT.glob('tests/**/*.'+extension))
    # The RX boundary tests execute these external reference inputs. Pin them in
    # recovery too, so a same-name RTL/FIFO/reader edit cannot resume silently.
    from .transport.rx72_reference import REFERENCE_INPUTS
    paths.extend(REPO/name for name in REFERENCE_INPUTS)
    from .transport.udp_reference import REFERENCE_INPUTS as UDP_REFERENCE_INPUTS
    paths.extend(REPO/name for name in UDP_REFERENCE_INPUTS)
    from .transport.platform_reference import REFERENCE_INPUTS as PLATFORM_REFERENCE_INPUTS
    paths.extend(REPO/name for name in PLATFORM_REFERENCE_INPUTS)
    from .transport.control_rx_reference import REFERENCE_INPUTS as CONTROL_RX_REFERENCE_INPUTS
    paths.extend(REPO/name for name in CONTROL_RX_REFERENCE_INPUTS)
    # Imported shared modules are pinned too, including currently untracked work.
    for directory in ['tools/helix_isac_demo', 'scripts', 'tools/helix_mp4_file_demo']:
        paths.extend((REPO / directory).glob('*.py'))
    paths.extend((REPO / 'scripts/helix_host').glob('*.py'))
    paths.extend((REPO/'lib').glob('*.cpp'))
    paths.extend((REPO/'include').glob('*.h'))
    paths.extend(REPO / name for name in (
        'matlab/helix_isac_stream_worker.m', 'matlab/helix_isac_extract_dmrs.m',
        'matlab/helix_host_backend.m', 'matlab/p0_sha256_file.m',
        'tools/helix_live_monitor/python/helix_monitor/canonical.py',
        'tools/helix_live_monitor/config/canonical_sources.json'))
    return {str(p.relative_to(REPO)): sha256(p) for p in sorted(set(paths)) if p.is_file()}


def save(*, status: str | None = None, objective: str | None = None,
         completed: list[str] | None = None, tests: list[dict] | None = None,
         unresolved: list[str] | None = None, next_action: str | None = None,
         processes: list[dict] | None = None) -> dict:
    state_path = PROJECT / 'state/CHECKPOINT.json'
    lock = PROJECT / 'state/.checkpoint.lock'
    with lock.open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        previous = load(state_path) if state_path.exists() else {}
        # None means preserve the latest committed field *under this lock*.
        # Explicit empty lists remain meaningful updates. Selecting previous
        # metadata in a caller before flock can overwrite a newer generation.
        status=previous['status'] if status is None else status
        objective=previous['current_objective'] if objective is None else objective
        completed=previous['completed'] if completed is None else completed
        tests=previous.get('tests',[]) if tests is None else tests
        unresolved=previous.get('unresolved',[]) if unresolved is None else unresolved
        next_action=previous['next_safe_action'] if next_action is None else next_action
        now = datetime.now(ZoneInfo('Asia/Taipei')).isoformat()
        generation = datetime.now(ZoneInfo('Asia/Taipei')).strftime('%Y%m%dT%H%M%S') + '_' + uuid.uuid4().hex[:8]
        state = dict(previous, schema='HELIX_REALTIME_CHECKPOINT_V1', generation=generation,
                     updated_at_asia_taipei=now, status=status, current_objective=objective,
                     git=dict(branch=git('branch', '--show-current').strip(), head=git('rev-parse', 'HEAD').strip(),
                              dirty_files=git('status', '--porcelain=v1', '--untracked-files=normal').splitlines()),
                     completed=completed, tests=tests, source_sha256=source_identity(),
                     running_processes=processes or [], unresolved=unresolved, next_safe_action=next_action,
                     modified_code=git('status', '--porcelain=v1', '--untracked-files=all', '--',
                                       str(PROJECT.relative_to(REPO))).splitlines())
        handoff = '\n'.join([
            '# HELIX Real-Time SISO ISAC 本機交接', '', f'更新：{now}；狀態：**{status}**；generation：`{generation}`。', '',
            '恢復請讀 README → 本文件 → state/CHECKPOINT.json → PROGRESS → Git status／最近 commits → 最後收據。',
            '執行 `scripts/helix-isac resume-check`，先處理 mismatch／不明程序，不能自動重發 RF。', '',
            f'目前目標：{objective}', '', '已完成：', '', *[f'- {v}' for v in completed], '',
            '驗證與收據（下列 PASS 的證據層級不會自動升級）：', '',
            *[f'- {t["name"]}：{t["status"]}；`{t.get("path", "N/A")}`' for t in tests], '',
            '未完成與限制：', '', *[f'- {v}' for v in unresolved], '', f'下一個安全動作：{next_action}', '',
            '硬體：本輪沒有新 RF、BOOT 部署、板卡命令或接線變更。當前實體板卡狀態 UNKNOWN；歷史 session 不等於當前資格。',
            '11/11 已完成 47-chunk campaigns、11/12 `_001`～`_004` single JPEG claims 不重跑、不繼承授權。',
            '新 RF 需要本次有界授權、lease、BOOT/session/recovery 與 P3 完成／fault 契約。', '',
            f'本輪追蹤程序：{len(processes or [])}。詳細身份／SHA／Git dirty list 見 CHECKPOINT.json。', '',
            '暫停：停止展開新工作，使用 `scripts/helix-isac pause` 保存；無法確認的操作標記 INTERRUPTED_OR_UNKNOWN。',
            '後續對話只須說「讀取 `HELIX_REALTIME_SISO_ISAC/docs/HANDOFF_CURRENT.md` 並繼續」。', ''
        ])
        old_progress = (PROJECT / 'docs/PROGRESS.md').read_text()
        progress = old_progress + f'\n{now} [{generation}] {status}：{objective}；' + '；'.join(
            f'{t["name"]}={t["status"]}' for t in tests) + '\n'
        generation_root = PROJECT / 'state/generations' / generation
        atomic_bytes(generation_root / 'HANDOFF_CURRENT.md', handoff.encode())
        atomic_bytes(generation_root / 'PROGRESS.md', progress.encode())
        state['documents'] = {'handoff': descriptor(generation_root / 'HANDOFF_CURRENT.md'),
                              'progress': descriptor(generation_root / 'PROGRESS.md')}
        atomic_json(generation_root / 'CHECKPOINT.json', state)
        atomic_bytes(PROJECT / 'docs/HANDOFF_CURRENT.md', handoff.encode())
        atomic_bytes(PROJECT / 'docs/PROGRESS.md', progress.encode())
        atomic_json(state_path, state)
        return state


def resume_check() -> dict:
    state = load(PROJECT / 'state/CHECKPOINT.json')
    mismatches = []
    for name, item in state.get('documents', {}).items():
        local = PROJECT / ('docs/HANDOFF_CURRENT.md' if name == 'handoff' else 'docs/PROGRESS.md')
        archived = Path(item['path'])
        if not archived.exists() or sha256(archived) != item['sha256']:
            mismatches.append('generation_document:' + name)
        if not local.exists() or sha256(local) != item['sha256']:
            mismatches.append('working_document:' + name)
    for relative, digest in state.get('source_sha256', {}).items():
        p = REPO / relative
        if not p.is_file() or sha256(p) != digest:
            mismatches.append(relative)
    if state.get('git', {}).get('head') != git('rev-parse', 'HEAD').strip():
        mismatches.append('git_head')
    if state.get('git', {}).get('branch') != git('branch', '--show-current').strip():
        mismatches.append('git_branch')
    return dict(status='CONSISTENT' if not mismatches else 'REVIEW_REQUIRED', mismatches=mismatches,
                checkpoint_status=state['status'], running_processes=state.get('running_processes', []),
                board=state.get('board'), next_safe_action=state['next_safe_action'])


def restore_documents() -> dict:
    """Recover convenience copies only from the last committed JSON pointer."""
    from .storage import checked
    with (PROJECT / 'state/.checkpoint.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        state = load(PROJECT / 'state/CHECKPOINT.json')
        documents = state.get('documents')
        if not documents:
            raise ValueError('no committed checkpoint generation')
        data = {name: checked(item, PROJECT / 'state/generations').read_bytes()
                for name, item in documents.items()}
        atomic_bytes(PROJECT / 'docs/HANDOFF_CURRENT.md', data['handoff'])
        atomic_bytes(PROJECT / 'docs/PROGRESS.md', data['progress'])
    return resume_check()

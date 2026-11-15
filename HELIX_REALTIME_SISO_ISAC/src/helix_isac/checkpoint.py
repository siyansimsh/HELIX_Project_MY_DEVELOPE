"""Recoverable generations. CHECKPOINT.json is committed last under flock."""
from __future__ import annotations
from datetime import datetime
import fcntl
from pathlib import Path
import subprocess
import uuid
from zoneinfo import ZoneInfo
from .storage import PROJECT, REPO, atomic_bytes, atomic_json, descriptor, load, sha256

DOCUMENT_FILES = {'current_status': 'CURRENT_STATUS.md', 'handoff': 'HANDOFF_CURRENT.md',
                  'progress': 'PROGRESS.md'}


def _short(value: str, limit: int = 220) -> str:
    value = ' '.join(value.split())
    return value if len(value) <= limit else value[:limit] + '…（詳見 checkpoint）'


def _current_status(state: dict) -> str:
    """Compact resume view; receipts and full history remain in their archives."""
    summary = state.get('status_summary', {})
    gates = summary.get('accepted_gates', [])
    blockers = summary.get('blockers', state.get('unresolved', []))[:5]
    return '\n'.join([
        '# HELIX 目前狀態', '',
        f'更新：{state["updated_at_asia_taipei"]}；狀態：**{state["status"]}**。',
        f'版本：`{state["git"]["branch"]}` / `{state["git"]["head"]}`。',
        f'Checkpoint：`{state["generation"]}`；source pins：{len(state["source_sha256"])}。', '',
        _short(state['current_objective']), '', '## 已完成的驗收門檻', '',
        *([f'- {_short(gate)}' for gate in gates[:8]] or ['- 尚未彙整；不能將收據數量當作整體驗收。']), '',
        '## 前五個 blockers', '',
        *([f'{i}. {_short(blocker)}' for i, blocker in enumerate(blockers, 1)] or ['目前未登記 blockers；不代表實體系統已驗收。']), '',
        '## 下一個安全動作', '', _short(state['next_safe_action'], 420), '',
        'Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。',
        f'完整狀態：[本世代 checkpoint](../state/generations/{state["generation"]}/CHECKPOINT.json)。',
        '追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。',
        '新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。', ''
    ])


def _progress_entry(previous: dict, state: dict) -> str:
    before = {(t['name'], t.get('path')): t for t in previous.get('tests', [])}
    after = {(t['name'], t.get('path')): t for t in state['tests']}
    changed = [t for key, t in after.items() if before.get(key) != t]
    removed = len(before.keys() - after.keys())
    details = '；'.join(f'{_short(t["name"], 100)}={t["status"]}' for t in changed[:8])
    if len(changed) > 8:
        details += f'；其餘 {len(changed)-8} 筆見本世代 checkpoint'
    return (f'\n{state["updated_at_asia_taipei"]} [{state["generation"]}] {state["status"]}：'
            f'{_short(state["current_objective"])}；驗證索引 {len(state["tests"])} 筆，新增/變更 {len(changed)}、移除 {removed}。'
            f'完整清單：../state/generations/{state["generation"]}/CHECKPOINT.json'
            + (f'；{details}' if details else '') + '\n')


def git(*args: str) -> str:
    return subprocess.check_output(['git', '-C', str(REPO), *args], text=True)


def source_identity() -> dict:
    paths = [*PROJECT.glob('src/**/*.py'), *PROJECT.glob('src/**/*.m'), *PROJECT.glob('src/**/*.cpp'),
             *PROJECT.glob('src/**/*.hpp'), *PROJECT.glob('src/**/*.c'), *PROJECT.glob('src/**/*.h'),
             *PROJECT.glob('web/*'), *PROJECT.glob('scripts/*'),
             *PROJECT.glob('tests/*.py'), *PROJECT.glob('tests/**/*.cpp'),
             *PROJECT.glob('tests/**/*.c'), *PROJECT.glob('tests/**/*.h')]
    for extension in ('sv','v','vhd','vh','tcl','ld'):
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
    from .transport.legacy_rx_reference import REFERENCE_INPUTS as LEGACY_RX_REFERENCE_INPUTS
    paths.extend(REPO/name for name in LEGACY_RX_REFERENCE_INPUTS)
    from .transport.legacy_ascii_reference import REFERENCE_NAMES as LEGACY_ASCII_REFERENCE_NAMES
    paths.extend(REPO/name for name in LEGACY_ASCII_REFERENCE_NAMES)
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
         processes: list[dict] | None = None, summary: dict | None = None) -> dict:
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
        summary=previous.get('status_summary', {}) if summary is None else summary
        for key, limit in [('accepted_gates', 8), ('blockers', 5)]:
            values=summary.get(key, [])
            if not isinstance(values, list) or len(values)>limit or any(not isinstance(v,str) for v in values):
                raise ValueError(f'status summary {key} must contain at most {limit} strings')
        now = datetime.now(ZoneInfo('Asia/Taipei')).isoformat()
        generation = datetime.now(ZoneInfo('Asia/Taipei')).strftime('%Y%m%dT%H%M%S') + '_' + uuid.uuid4().hex[:8]
        state = dict(previous, schema='HELIX_REALTIME_CHECKPOINT_V1', generation=generation,
                     updated_at_asia_taipei=now, status=status, current_objective=objective,
                     git=dict(branch=git('branch', '--show-current').strip(), head=git('rev-parse', 'HEAD').strip(),
                              dirty_files=git('status', '--porcelain=v1', '--untracked-files=normal').splitlines()),
                     completed=completed, tests=tests, source_sha256=source_identity(), status_summary=summary,
                     running_processes=processes or [], unresolved=unresolved, next_safe_action=next_action,
                     modified_code=git('status', '--porcelain=v1', '--untracked-files=all', '--',
                                       str(PROJECT.relative_to(REPO))).splitlines())
        handoff = '\n'.join([
            '# HELIX Real-Time SISO ISAC 本機交接', '', f'更新：{now}；狀態：**{status}**；generation：`{generation}`。', '',
            '恢復先讀 [CURRENT_STATUS.md](CURRENT_STATUS.md)，再核對 checkpoint／Git／所需收據；只有追查特定歷史才讀完整本文件、PROGRESS 或實驗索引。',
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
        progress = old_progress + _progress_entry(previous, state)
        generation_root = PROJECT / 'state/generations' / generation
        current_status = _current_status(state)
        atomic_bytes(generation_root / 'CURRENT_STATUS.md', current_status.encode())
        atomic_bytes(generation_root / 'HANDOFF_CURRENT.md', handoff.encode())
        atomic_bytes(generation_root / 'PROGRESS.md', progress.encode())
        state['documents'] = {'current_status': descriptor(generation_root / 'CURRENT_STATUS.md'),
                              'handoff': descriptor(generation_root / 'HANDOFF_CURRENT.md'),
                              'progress': descriptor(generation_root / 'PROGRESS.md')}
        atomic_json(generation_root / 'CHECKPOINT.json', state)
        atomic_bytes(PROJECT / 'docs/CURRENT_STATUS.md', current_status.encode())
        atomic_bytes(PROJECT / 'docs/HANDOFF_CURRENT.md', handoff.encode())
        atomic_bytes(PROJECT / 'docs/PROGRESS.md', progress.encode())
        atomic_json(state_path, state)
        return state


def resume_check() -> dict:
    state = load(PROJECT / 'state/CHECKPOINT.json')
    mismatches = []
    for name, item in state.get('documents', {}).items():
        if name not in DOCUMENT_FILES:
            mismatches.append('unknown_generation_document:' + name)
            continue
        local = PROJECT / 'docs' / DOCUMENT_FILES[name]
        archived = Path(item['path'])
        if not archived.exists() or sha256(archived) != item['sha256']:
            mismatches.append('generation_document:' + name)
        if not local.exists() or sha256(local) != item['sha256']:
            mismatches.append('working_document:' + name)
    if 'current_status' not in state.get('documents', {}) and (PROJECT/'docs/CURRENT_STATUS.md').exists():
        mismatches.append('unbound_current_status_document')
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
        if not set(data).issubset(DOCUMENT_FILES):
            raise ValueError('unknown generation document')
        for name, content in data.items():
            atomic_bytes(PROJECT / 'docs' / DOCUMENT_FILES[name], content)
    return resume_check()

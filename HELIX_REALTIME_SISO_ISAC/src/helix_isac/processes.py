"""Owned process evidence across Host/restricted PID namespaces."""
from __future__ import annotations
from pathlib import Path
import time
from .storage import PROJECT, atomic_json, checked, descriptor, load


def namespace_id() -> str:
    return str(Path('/proc/self/ns/pid').readlink())


def process_identity(pid: int) -> dict | None:
    try:
        stat = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
        if stat[0] == 'Z':
            return None
        return dict(pid=pid, start_ticks=int(stat[19]), pid_namespace=namespace_id(),
                    boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    except (FileNotFoundError, ProcessLookupError):
        return None
    except PermissionError:
        return dict(pid=pid, observation='UNAVAILABLE')


def observed_state(record: dict) -> str:
    identity = record.get('process_identity')
    registry = record.get('registry_path')
    if registry and Path(registry).exists():
        latest = load(Path(registry))
        if latest.get('process_identity') == identity and latest.get('pid')==record.get('pid') and latest.get('root')==record.get('root'):
            record = latest
    if not isinstance(identity, dict) or 'start_ticks' not in identity:
        return _audited_parent_wait(record)
    if record.get('terminal'):
        try:
            terminal = load(checked(record['terminal'], Path(record['root'])))
            if terminal.get('schema') == 'HELIX_OWNED_PROCESS_TERMINAL_V1' and \
               terminal.get('process_identity') == identity and terminal.get('observed_terminal') is True:
                if record.get('kind')=='HOST_RTL_RUNNER':
                    completion=Path(record['root']).parent/'RUNNER_RECEIPT.json'
                    if not completion.exists():return 'FINALIZING_RUNNER_RECEIPT'
                    receipt=load(completion)
                    if receipt.get('schema')!='HELIX_RTL_RUNNER_RECEIPT_V1' or receipt.get('terminal')!=record['terminal']:
                        return 'UNKNOWN_RUNNER_RECEIPT_IDENTITY'
                    if load(checked(receipt['process'],Path(record['root'])))['process_identity']!=identity:
                        return 'UNKNOWN_RUNNER_RECEIPT_IDENTITY'
                    if any(not observed_state(row).startswith('STOPPED') for row in receipt.get('owned_processes_after',[])):
                        return 'UNKNOWN_RUNNER_CLEANUP'
                return 'STOPPED_WITNESSED'
        except (OSError, ValueError, KeyError):
            return 'UNKNOWN_TERMINAL_IDENTITY'
    if not identity.get('pid_namespace'):
        return 'UNKNOWN_LEGACY_NAMESPACE'
    if identity['pid_namespace'] != namespace_id():
        return 'UNKNOWN_FOREIGN_PID_NAMESPACE'
    actual = process_identity(record['pid'])
    if actual and actual.get('observation') == 'UNAVAILABLE':
        return 'UNKNOWN_PROCESS_ACCESS'
    if actual==identity:return 'RUNNING'
    if record.get('kind')=='HOST_RTL_RUNNER':return 'UNKNOWN_RUNNER_WAIT_WITNESS'
    return 'STOPPED_ORIGIN_PID_MISSING_OR_REUSED'


def _audited_parent_wait(record: dict) -> str:
    """A separately pinned origin wait can prove exit without inventing ticks.

    This only resolves short-lived children whose original parent stored a
    matching wait return. Missing PID/start identity alone remains UNKNOWN.
    Historical process/terminal/worker receipts are never rewritten.
    """
    if record.get('process_identity') is not None or not record.get('parent_wait_audit'):
        return 'UNKNOWN_IDENTITY'
    try:
        audit=load(checked(record['parent_wait_audit'],Path(record['root'])))
        if audit['schema']!='HELIX_PARENT_WAIT_AUDIT_V1':raise ValueError('audit schema')
        original=load(checked(audit['child_process'],Path(record['root'])))
        if any(original.get(k)!=record.get(k) for k in ['pid','process_identity','root','kind']):raise ValueError('child differs')
        if audit['child_terminal']!=record['terminal']:raise ValueError('terminal differs')
        terminal=load(checked(audit['child_terminal'],Path(record['root'])))
        if terminal['schema']!='HELIX_OWNED_PROCESS_TERMINAL_V1' or terminal['process_identity'] is not None or \
           terminal['observation_kind']!='WAIT_RETURNED' or terminal['observed_terminal'] is not True or \
           type(terminal['returncode']) is not int:raise ValueError('not a wait')
        parent=load(checked(audit['parent_process']));parent_terminal=load(checked(audit['parent_terminal']))
        identity=parent['process_identity']
        if not isinstance(identity,dict) or 'start_ticks' not in identity or \
           parent['root']!=str(Path(record['root']).parent/'runner') or \
           parent_terminal['schema']!='HELIX_OWNED_PROCESS_TERMINAL_V1' or \
           parent_terminal['process_identity']!=identity or parent_terminal['observed_terminal'] is not True or \
           parent_terminal['observation_kind']!='WAIT_RETURNED' or \
           terminal['observer_pid_namespace']!=identity['pid_namespace'] or \
           terminal['observed_host_monotonic_ns']>parent_terminal['observed_host_monotonic_ns']:raise ValueError('origin parent differs')
        execution=load(checked(audit['execution_receipt']))
        rows=[r for r in execution['commands'] if r['process']==audit['child_process'] and r['terminal']==audit['child_terminal']]
        if len(rows)!=1 or rows[0]['returncode']!=terminal['returncode']:raise ValueError('unmatched wait')
        checked(rows[0]['command']);checked(rows[0]['stdout']);checked(rows[0]['stderr'])
        checked(audit['executed_parent_source'])
        archive=load(checked(execution['source_archive']))
        if not any(row['archive']==audit['executed_parent_source'] for row in archive['files']):raise ValueError('source not archived')
        return 'STOPPED_MATCHED_PARENT_WAIT_NO_START_IDENTITY'
    except (OSError,ValueError,KeyError,TypeError):
        return 'UNKNOWN_PARENT_WAIT_AUDIT'


def publish_terminal(record: dict, registry_path: Path, *, returncode=None,
                     observation='WAIT_RETURNED') -> dict:
    """Only call after wait/poll returned or an origin-context audit proved exit."""
    path = Path(record['root'])/'PROCESS_TERMINAL.json'
    if path.exists():
        old = load(path)
        if old.get('process_identity') != record['process_identity']:
            raise ValueError('terminal receipt belongs to another process')
    else:
        atomic_json(path, dict(schema='HELIX_OWNED_PROCESS_TERMINAL_V1',
            process_identity=record['process_identity'], observed_terminal=True,
            returncode=returncode, observation_kind=observation,
            observer_pid_namespace=namespace_id(), observed_host_monotonic_ns=time.monotonic_ns(),
            hardware_accessed=False))
    updated = {k: v for k, v in record.items() if k not in ('registry_path', 'process_observation')}
    updated['terminal'] = descriptor(path)
    atomic_json(registry_path, updated)
    return updated


def registry_records():
    directory = PROJECT/'state/runtime'
    for path in [directory/'CURRENT.json', *directory.glob('PROCESS_*.json')]:
        if path.exists():
            yield dict(load(path), registry_path=str(path))


def tracked_processes():
    return [dict(row, process_observation=observed_state(row)) for row in registry_records()
            if not observed_state(row).startswith('STOPPED')]


def host_admission_error(project: Path, epoch: int) -> str | None:
    """Call under the operation lock; resume never clears old cancellation."""
    marker=project/'state/runtime/STOP_ALL.json'
    if not marker.exists():return None
    value=load(marker);requested=value.get('requested_host_monotonic_ns',0)
    if requested>=epoch:return 'STOP_DURING_PREFLIGHT'
    resumed=value.get('resumed_host_monotonic_ns',0)>requested
    if value.get('requested_action')=='pause' and not resumed:return 'HOST_PAUSED_REQUIRES_EXPLICIT_RESUME'
    if value.get('finalized') is False and not resumed:return 'HOST_STOP_FINALIZING'
    return None

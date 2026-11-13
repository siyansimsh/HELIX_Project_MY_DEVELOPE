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
    if not isinstance(identity, dict) or 'start_ticks' not in identity:
        return 'UNKNOWN_IDENTITY'
    registry = record.get('registry_path')
    if registry and Path(registry).exists():
        latest = load(Path(registry))
        if latest.get('process_identity') == identity:
            record = latest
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
                    if receipt.get('owned_processes_after'):return 'UNKNOWN_RUNNER_CLEANUP'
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

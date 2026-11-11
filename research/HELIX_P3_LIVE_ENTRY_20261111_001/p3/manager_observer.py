#!/usr/bin/env python3
"""Isolated three-chunk adapter for the unchanged e81 dual-core manager.

Import, source checks and receipt validation are file-only. Only start() may
launch Hardware Manager, after explicit live authority checks. This module
does not issue acquisition, RF, reset, rearm or programming commands.
"""
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
PREP = Path('/home/lab609/HELIX_Project_My_Develope/research/HELIX_BW_COMPARISON_CRC_ROOTCAUSE_MP4_001/fingerprint_capture_prep_001')
_spec = importlib.util.spec_from_file_location('three_chunk_existing_capture_binding', PREP / 'capture_binding.py')
_binding = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_binding)
REPO, HELPER, VIVADO = _binding.REPO, _binding.HELPER, _binding.VIVADO
UUIDS = {'input': 'DD8886AE9AB355ACBFAC2AFA1DE3C9DF',
         'frequency': 'B4C0FE667DFC58F39538D3022463CEEF'}


class CaptureFailure(RuntimeError):
    def __init__(self, errors, result=None):
        self.errors, self.result = list(errors), result
        super().__init__('CAPTURE_OBSERVATION_FAILED: ' + '; '.join(self.errors))


def descriptor(path):
    return _binding.descriptor(path)


def exclusive(path, content):
    with Path(path).open('x') as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())


def fields(path):
    result = {}
    for line in Path(path).read_text().splitlines():
        if '=' not in line:
            continue
        key, value = line.split('=', 1)
        if key in result:
            raise ValueError(f'DUPLICATE_RECEIPT_FIELD:{path}:{key}')
        result[key] = value
    return result


def event(root, name):
    with (Path(root) / 'HOST_STAGE_TIMELINE.jsonl').open('a') as stream:
        stream.write(json.dumps(dict(event=name,
                     utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                     host_monotonic_ns=time.monotonic_ns(),
                     scope='HOST_STAGE_NOT_FPGA_CLOCK')) + '\n')
        stream.flush()
        os.fsync(stream.fileno())


def source_descriptors():
    contract = _binding.static_contract()
    return dict(observer_helper=contract['sources']['helper'],
                observer_support=contract['sources']['support'],
                observer_base_support=contract['sources']['base_support'],
                observer_gate_support=contract['sources']['gate_support'],
                observer_adapter=descriptor(__file__))


def validate_capture_authority(path, chunk):
    """Additional capture gate; caller must also run the original Q29 gate.

    Fixture authority is never accepted here. This function creates neither
    authority nor a claim. Valid authority is supplied by a later approved run.
    """
    authority = json.loads(Path(path).read_text())
    if any(authority.get(k) for k in ('test_fixture','offline_fixture','mock_only')):
        raise RuntimeError('OFFLINE_FIXTURE_NOT_LIVE_AUTHORITY')
    total=authority.get('budget',{}).get('acquisition_processes')
    if type(total) is not int or not 1<=total<=256:
        raise RuntimeError('FINITE_OBSERVER_BUDGET_REQUIRED')
    expected_budget = dict(acquisition_processes=total, persistent_matlab_processes=1,
                           tx_reservations=2*total, triggerTX=2*total, triggerRX=total, retries=0)
    observer_budget = dict(input_ila_arms=total, input_ila_collects=total,
                           frequency_ila_arms=total, frequency_ila_collects=total,
                           rearm=0, retry=0)
    if (authority.get('contract') != 'HELIX_QPSK_BOUNDED_LIVE_AUTHORIZATION_V1' or
            authority.get('execution_authorized') is not True or
            authority.get('live_execution_authorized') is not True or
            authority.get('status') != 'LIVE_AUTHORIZED' or
            authority.get('budget') != expected_budget or
            authority.get('approved_budget') != expected_budget or
            authority.get('approved_observer_budget') != observer_budget or
            authority.get('user_approval') is None or
            authority.get('session_id') is None):
        raise RuntimeError('EXPLICIT_CAPTURE_LIVE_AUTHORITY_REQUIRED')
    if (authority.get('ila_arms') != 2*total or authority.get('ila_collects') != 2*total or
            authority.get('ila_chunk_indices') != list(range(total)) or
            chunk.get('wire_index') not in range(total)):
        raise RuntimeError('THREE_CHUNK_ILA_BUDGET_REQUIRED')
    for key, expected in source_descriptors().items():
        if authority.get(key) != expected:
            raise RuntimeError(f'OBSERVER_AUTH_SOURCE_MISMATCH:{key}')
    if not authority.get('batch_id') or not chunk.get('attempt_id'):
        raise RuntimeError('CAPTURE_BATCH_RUN_ID_REQUIRED')
    deadline = datetime.datetime.strptime(authority['expires_utc'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=datetime.timezone.utc)
    if datetime.datetime.now(datetime.timezone.utc) >= deadline:
        raise RuntimeError('AUTHORIZATION_EXPIRED_BEFORE_CAPTURE')
    return authority


class ChunkObserver:
    """Original 45s start / 300s finish / 10s terminate, strict result gate.

    The original helper always attempts the other armed core on a collect
    exception. Validation occurs after that manager exits, preserving this
    bounded collection behavior. No signal causes a second arm.
    """
    def __init__(self, root, authorization_path, chunk, *, authority_validator=None):
        self.root, self.auth, self.chunk = Path(root), Path(authorization_path), chunk
        self.index = chunk['wire_index']
        self.attempt = self.root / f'C{self.index}_ILA'
        self.proc = self.out = self.err = None
        self.authority_validator = authority_validator
        self.authority = None
        self.result = None

    def _content_fields(self):
        """Read-only capture-to-content binding; no frame-pairing inference.

        Full production chunks always carry these descriptors through the
        original Q29 validator. Minimal nonlive observer-unit fixtures may omit
        them; the live coordinator never supplies a partial chunk.
        """
        result = {}
        for key, prefix in (('plan', 'chunk_plan'), ('waveform', 'measured_waveform'),
                            ('reference', 'expected_tb')):
            if key not in self.chunk:
                continue
            value = self.chunk[key]
            if descriptor(value['path']) != value:
                raise RuntimeError(f'CAPTURE_CHUNK_DESCRIPTOR_MISMATCH:{key}')
            result[f'{prefix}_path'] = value['path']
            result[f'{prefix}_sha256'] = value['sha256']
        return result

    def start(self):
        if not callable(self.authority_validator):
            raise RuntimeError('ORIGINAL_PARENT_AND_SESSION_AUTHORITY_VALIDATOR_REQUIRED')
        self.authority = validate_capture_authority(self.auth, self.chunk)
        self.authority_validator(self.auth, self.chunk)
        a = self.authority
        # All single-use tokens are checked before creation of this one.
        for index in a['ila_chunk_indices']:
            token = Path(str(self.auth) + f'.ila_consumed.C{index}')
            if token.exists() and index >= self.index:
                raise RuntimeError(f'ILA_AUTH_CONSUMED_OR_OUT_OF_ORDER:C{index}')
            if index < self.index and not token.exists():
                raise RuntimeError(f'PRIOR_ILA_AUTH_NOT_CONSUMED:C{index}')
        self.attempt.mkdir(exist_ok=False)
        sources = source_descriptors()
        context = dict(attempt_dir=str(self.attempt.resolve()), batch_id=a['batch_id'],
                       chunk_index=str(self.index), run_id=self.chunk['attempt_id'],
                       expires_utc=a['expires_utc'],
                       helper_sha256=sources['observer_helper']['sha256'],
                       support_sha256=sources['observer_support']['sha256'],
                       base_support_path=sources['observer_base_support']['path'],
                       base_support_sha256=sources['observer_base_support']['sha256'],
                       gate_support_path=sources['observer_gate_support']['path'],
                       gate_support_sha256=sources['observer_gate_support']['sha256'],
                       python_path='/usr/bin/python3')
        context.update(self._content_fields())
        exclusive(self.attempt / 'ATTEMPT_CONTEXT.receipt', ''.join(f'{k}={v}\n' for k, v in context.items()))
        exclusive(Path(str(self.auth) + f'.ila_consumed.C{self.index}'),
                  json.dumps(dict(batch_id=a['batch_id'],
                                  scope=f'C{self.index}_TWO_CORES_ONE_ATTEMPT',
                                  authorization=descriptor(self.auth))) + '\n')
        self.out = (self.attempt / 'VIVADO.stdout').open('x')
        self.err = (self.attempt / 'VIVADO.stderr').open('x')
        self.proc = subprocess.Popen(_binding.prepared_manager_argv(self.attempt / 'ATTEMPT_CONTEXT.receipt'),
                                     cwd=REPO, stdout=self.out, stderr=self.err)
        event(self.root, f'C{self.index}_ILA_MANAGER_STARTED')
        limit = time.monotonic() + 45
        self._wait_receipt('ARM.receipt', limit, .1)
        problems = self._arm_errors()
        if problems:
            raise CaptureFailure(problems)
        self.signal('START_REQUEST')
        self._wait_receipt('START_PERMITTED.receipt', limit, .05)
        problems = self._permit_errors()
        if problems:
            raise CaptureFailure(problems)
        event(self.root, f'C{self.index}_BOTH_ILA_WAITING')

    def _wait_receipt(self, name, limit, interval):
        while not (self.attempt / name).exists():
            if self.proc.poll() is not None:
                raise RuntimeError(f'CHUNK_ILA_MANAGER_EXIT_BEFORE:{name}')
            if time.monotonic() >= limit:
                raise RuntimeError(f'CHUNK_ILA_ORIGINAL_START_DEADLINE:{name}')
            time.sleep(interval)

    def signal(self, kind):
        if kind not in ('START_REQUEST', 'CHUNK_DONE', 'CANCEL'):
            raise ValueError(f'UNKNOWN_MANAGER_SIGNAL:{kind}')
        path = self.attempt / f'{kind}.receipt'
        if self.attempt.exists() and not path.exists():
            exclusive(path, f'status={kind}\n')

    def _context(self):
        c = fields(self.attempt / 'ATTEMPT_CONTEXT.receipt')
        a = self.authority or json.loads(self.auth.read_text())
        expected = dict(attempt_dir=str(self.attempt.resolve()), batch_id=a['batch_id'],
                        chunk_index=str(self.index), run_id=self.chunk['attempt_id'],
                        expires_utc=a['expires_utc'], python_path='/usr/bin/python3')
        sources = source_descriptors()
        expected.update(helper_sha256=sources['observer_helper']['sha256'],
                        support_sha256=sources['observer_support']['sha256'],
                        base_support_path=sources['observer_base_support']['path'],
                        base_support_sha256=sources['observer_base_support']['sha256'],
                        gate_support_path=sources['observer_gate_support']['path'],
                        gate_support_sha256=sources['observer_gate_support']['sha256'])
        expected.update(self._content_fields())
        errors = [f'CONTEXT_IDENTITY:{k}' for k, v in expected.items() if c.get(k) != v]
        return c, descriptor(self.attempt / 'ATTEMPT_CONTEXT.receipt')['sha256'], errors

    def _read_checked(self, name, expected, errors):
        try:
            values = fields(self.attempt / name)
        except Exception as error:
            errors.append(f'RECEIPT_UNREADABLE:{name}:{type(error).__name__}:{error}')
            return {}
        for key, value in expected.items():
            if values.get(key) != value:
                errors.append(f'RECEIPT_IDENTITY:{name}:{key}')
        return values

    def _arm_errors(self):
        try:
            context, sha, errors = self._context()
        except Exception as error:
            return [f'CONTEXT_UNREADABLE:{type(error).__name__}:{error}']
        arm = self._read_checked('ARM.receipt',
              dict(status='BOTH_ARMED_BEFORE_RUNNER', context_sha256=sha,
                   input_uuid=UUIDS['input'], frequency_uuid=UUIDS['frequency']), errors)
        for core in UUIDS:
            if 'WAIT' not in arm.get(f'{core}_arm_status', '').upper():
                errors.append(f'ARM_CORE_NOT_WAITING:{core}')
            self._read_checked(f'ARM_{core}.receipt', dict(status='ARM_RETURNED_SUCCESS',
                 context_sha256=sha, batch_id=context.get('batch_id'), core=core, uuid=UUIDS[core]), errors)
        self._shared_capture_identity(arm, 'ARM.receipt', errors)
        return errors

    def _permit_errors(self):
        errors = []
        sha = descriptor(self.attempt / 'ATTEMPT_CONTEXT.receipt')['sha256']
        self._read_checked('START_PERMITTED.receipt', dict(status='BOTH_WAITING', context_sha256=sha), errors)
        return errors

    def _shared_capture_identity(self, values, label, errors):
        artifacts = _binding.static_contract()['artifacts']
        expected = dict(bit_path=artifacts['bit']['path'], bit_sha256=artifacts['bit']['sha256'],
                        ltx_path=artifacts['ltx']['path'], ltx_sha256=artifacts['ltx']['sha256'],
                        input_uuid=UUIDS['input'], frequency_uuid=UUIDS['frequency'],
                        input_trigger_position='12288', frequency_trigger_position='0',
                        **{'input.CONTROL.DATA_DEPTH': '131072', 'frequency.CONTROL.DATA_DEPTH': '16384',
                           'input.CONTROL.CAPTURE_MODE': 'ALWAYS', 'frequency.CONTROL.CAPTURE_MODE': 'BASIC',
                           'frame_pairing': 'NOT_ASSUMED_FROM_RUN_ID_OR_TRIGGER_TYPE'})
        for key, value in expected.items():
            if values.get(key) != value:
                errors.append(f'CAPTURE_SOURCE_OR_CONFIG:{label}:{key}')

    def finish(self):
        if self.result is not None:
            if self.result['errors']:
                raise CaptureFailure(self.result['errors'], self.result)
            return self.result
        errors = []
        rc = None
        if self.proc is None:
            # Start may fail before Popen; do not invent a collect process.
            errors.append('MANAGER_NOT_STARTED')
        else:
            try:
                rc = self.proc.wait(timeout=300)
            except subprocess.TimeoutExpired:
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait()
                rc = 'TIMEOUT_TERMINATED'
            except Exception as error:
                errors.append(f'MANAGER_WAIT_EXCEPTION:{type(error).__name__}:{error}')
            if rc != 0:
                errors.append(f'MANAGER_NONZERO_EXIT:{rc}')
        # Only after the unchanged manager has attempted both bounded collects.
        try:
            errors.extend(self._arm_errors())
            errors.extend(self._permit_errors())
            _, sha, context_errors = self._context()
            errors.extend(context_errors)
            collected = self._read_checked('COLLECT.receipt',
                         dict(status='BOTH_EXPORTED_PENDING_PARSER', context_sha256=sha,
                              input_status='EXPORTED_THIS_ATTEMPT', frequency_status='EXPORTED_THIS_ATTEMPT',
                              input_csv=str(self.attempt / 'OFDM_INPUT.csv'),
                              frequency_csv=str(self.attempt / 'S02S03.csv')),
                         errors)
            self._shared_capture_identity(collected, 'COLLECT.receipt', errors)
            for core in UUIDS:
                for stage in ('before', 'after'):
                    status_path = collected.get(f'{core}_{stage}_status')
                    expected_path = self.attempt / f'STATUS_{core}_{stage.upper()}_UPLOAD.receipt'
                    if status_path != str(expected_path):
                        errors.append(f'COLLECT_STATUS_PATH_IDENTITY:{core}:{stage}')
                    self._read_checked(expected_path.name,
                         dict(context_sha256=sha, core=core, uuid=UUIDS[core], stage=f'{stage.upper()}_UPLOAD'), errors)
        except Exception as error:
            errors.append(f'COLLECT_VALIDATION_EXCEPTION:{type(error).__name__}:{error}')
        artifacts = {}
        for name in ('OFDM_INPUT.csv', 'OFDM_INPUT.ila', 'S02S03.csv', 'S02S03.ila'):
            try:
                item = descriptor(self.attempt / name)
                artifacts[name] = item
                if item['size_bytes'] == 0:
                    errors.append(f'CAPTURE_ARTIFACT_EMPTY:{name}')
            except Exception as error:
                errors.append(f'CAPTURE_ARTIFACT_MISSING_OR_UNREADABLE:{name}:{type(error).__name__}')
        self.result = dict(manager_exit=rc, collect_receipt=str(self.attempt / 'COLLECT.receipt'),
                           chunk_index=self.index, run_id=self.chunk['attempt_id'],
                           errors=errors, artifacts=artifacts, no_rearm=True, additional_rf=0,
                           input_output_same_frame_evidence='UNRESOLVED',
                           physical_tx_occurrence_evidence='UNRESOLVED')
        try:
            if self.attempt.exists():
                exclusive(self.attempt / 'MANAGER_EXIT.json', json.dumps(self.result, indent=2) + '\n')
                exclusive(self.attempt / 'CAPTURE_VALIDATION.json', json.dumps(dict(
                    status='PASS' if not errors else 'OBSERVATION_FAIL', **self.result), indent=2) + '\n')
                event(self.root, f'C{self.index}_ILA_MANAGER_FINISHED')
        finally:
            if self.out:
                self.out.close()
            if self.err:
                self.err.close()
        if errors:
            raise CaptureFailure(errors, self.result)
        return self.result

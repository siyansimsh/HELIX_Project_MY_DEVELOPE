#!/usr/bin/env python3
"""Offline P0 integration; synthetic grid stimulus only, zero hardware/TX.

Reuses HLXAPPV1, supplied-TB TX7.2x generation, fixed RX7.2x decoder core,
versioned receipt validation and the existing anti-copy assembler.
"""
from __future__ import annotations
import argparse
import array
import datetime
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
import helix_p0_protocol as p0
import helix_p0_rx7_adapter as adapter

REPO = Path(__file__).resolve().parents[1]
CONFIG = REPO / 'experiments/p0/p0_fresh016_rx7_2x_offline.json'
KIND = 'SYNTHETIC_DIGITAL_PATH_STIMULUS'


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write('\n')


def load(path: Path):
    return json.loads(path.read_text())


def descriptor(root: Path, path: Path) -> dict:
    return dict(path=path.relative_to(root).as_posix(), size_bytes=path.stat().st_size,
                sha256=p0.sha256_file(path))


def priming_contract() -> dict:
    return dict(mode='RX_DISABLED_CONTROL_EVENT', status='NOT_EXECUTED_OFFLINE',
                rx_enabled=False, grid=None, decoded_tb=None, assembler_eligible=False,
                barrier=dict(address='0xB000A000', bit=0,
                             required_live_transition='0->1', transition_observed=False))


def matlab_call(function: str, argument: Path, root: Path, phase: str, matlab: str) -> None:
    def quote(p):
        return str(p).replace("'", "''")
    argv=[matlab, '-batch', f"addpath('{quote(REPO / 'matlab')}'); {function}('{quote(argument)}');"]
    env=os.environ.copy()
    env['MATLAB_PREFDIR']=str(root/'matlab_preferences')
    env.pop('HELIX_REPRO_SUCCESSOR_OFFLINE_FIXTURE', None)
    (root/'matlab_preferences').mkdir(exist_ok=True)
    write_json(root/f'{phase}_command.json', dict(argv=argv, hardware_accessed=False,
                tx_reservations=0, started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
    with (root/f'{phase}.stdout').open('x') as out, (root/f'{phase}.stderr').open('x') as err:
        proc=subprocess.Popen(argv, cwd=root, env=env, stdout=out, stderr=err)
        write_json(root/f'{phase}_pid.json',dict(pid=proc.pid))
        code=proc.wait()
    (root/f'{phase}_exit_code.txt').write_text(str(code)+'\n')
    if code:
        raise RuntimeError(f'{phase} exited {code}; see {root / (phase + ".stdout")}')


def make_synthetic_grid(waveform: Path, output: Path) -> None:
    """Identity frequency-grid model; not time-domain replay or an RF capture."""
    raw=waveform.read_bytes()
    if len(raw) != 97440:
        raise ValueError('TX waveform must be exactly 97440 bytes')
    x=array.array('h');x.frombytes(raw)
    if sys.byteorder != 'little': x.byteswap()
    y=array.array('h',(int(math.copysign(math.floor(abs(v)/16 + .5), v)) for v in x))
    if sys.byteorder != 'little': y.byteswap()
    with output.open('xb') as f: f.write(y.tobytes())


def prepare_rx(root: Path, config: dict) -> Path:
    tx=root/'tx';rx=root/'rx';(rx/'provenance').mkdir(parents=True)
    (rx/'synthetic_grids').mkdir()
    profile_path=REPO/config['canonical_profile']
    if p0.sha256_file(profile_path) != config['canonical_profile_sha256']:
        raise ValueError('canonical profile pin mismatch')
    profile=load(profile_path)
    sources=dict(waveform_profile=profile_path,
                 analyzer=REPO/'matlab/p0_decode_rx7_2x.m',
                 tx_reference=(profile_path.parent/profile['artifacts']['mat_reference']['path']).resolve(),
                 ptrs=REPO/'matlab/decoding_functions/Dmrs_Ptrs_Ssb_symbs.mat')
    names=dict(waveform_profile='profile.json', analyzer='p0_decode_rx7_2x.m',
               tx_reference='public_phy.mat', ptrs='ptrs.mat')
    pins={}
    for key, source in sources.items():
        dest=rx/'provenance'/names[key];shutil.copyfile(source,dest);pins[key]=descriptor(rx,dest)
    seq=load(tx/'sequence_manifest.json')
    measured=[entry for entry in seq['entries'] if entry['role']=='measured']
    if len(measured)!=5 or len({entry['tb']['sha256'] for entry in measured})!=5:
        raise ValueError('five different application TBs required')
    entries=[]
    for index, entry in enumerate(measured):
        waveform=tx/entry['waveform']['path']
        if p0.sha256_file(waveform) != entry['waveform']['sha256']:
            raise ValueError('waveform pin mismatch')
        grid=rx/'synthetic_grids'/f'Attempt_{index}.bin';make_synthetic_grid(waveform,grid)
        entries.append(dict(attempt_index=index, analyzer_packet_index=index,
                            attempt_id=f'OFFLINE_P0_CHUNK_{index}', expected_chunk_index=index,
                            grid=descriptor(rx,grid), source_tx_waveform_sha256=entry['waveform']['sha256']))
    manifest=dict(schema_version=5,evidence_kind=KIND,hardware_accessed=False,tx_reservations=0,
        target_boot='Fresh016 (compatibility target; no board accessed)',dry_run=True,
        priming=priming_contract(),rf=dict(center_frequency_mhz=4900,environment='OFFLINE_IDENTITY_GRID_MODEL'),
        phy=profile['phy'],capture=dict(status='complete',requested_packets=5,received_packets=5,
            receive_failures=0,expected_rx_bytes_per_packet=97440,rx_bytes_per_packet=97440,
            meaning='complete synthetic inputs, not live captures'),
        control=dict(runtime_ssb_delay=10392,barrier_observed=False,provenance=dict(
            post_decoder_sha256=pins['analyzer']['sha256'],mat_reference_sha256=pins['tx_reference']['sha256'],
            waveform_profile_sha256=pins['waveform_profile']['sha256'])),
        inputs=dict(public_phy=pins['tx_reference'],ptrs=pins['ptrs'],grids=entries),
        synthetic_model=config['synthetic_model'])
    write_json(rx/'manifest.json',manifest)
    write_json(root/'rx_input_inventory.json',dict(provenance=pins,contains_application_tx_tb=False,
                    contains_original_fixture=False,canonical_mat_loaded_variables=['simParameters'],
                    note='Canonical public MAT also stores an unrelated fixed trBlk; decoder never loads it.'))
    return rx


def build_receipt(rx: Path) -> Path:
    manifest=load(rx/'manifest.json');summary=load(rx/'decode/summary.json')
    if not summary['totals']['all_decoded_crc_pass'] or not summary['totals']['delivery_complete']:
        raise ValueError('fixed decoder failed; inspect rx/decode/summary.json')
    files=dict(runner_manifest=rx/'manifest.json',waveform_profile=rx/'provenance/profile.json',
               analyzer=rx/'provenance/p0_decode_rx7_2x.m',analyzer_summary=rx/'decode/summary.json',
               tx_reference=rx/'provenance/public_phy.mat')
    attempts=[]
    for entry, result in zip(manifest['inputs']['grids'], summary['packets'], strict=True):
        attempts.append(dict(attempt_index=entry['attempt_index'],analyzer_packet_index=result['packet_index'],
            attempt_id=result['attempt_id'],role='data',expected_chunk_index=entry['expected_chunk_index'],
            grid=entry['grid'],decoded_tb=result['decoded_tb'],decode_status='DECODED',
            nr_tb_crc_pass=result['nr_tb_crc_pass'],nr_tb_crc_remainder=result['nr_tb_crc_remainder'],
            code_block_crc_errors=result['code_block_crc_errors']))
    receipt=dict(schema_version=2,contract=adapter.OFFLINE_RECEIPT_CONTRACT,
        evidence_kind=KIND,hardware_accessed=False,tx_reservations=0,priming=manifest['priming'],
        source=dict(profile_id=load(files['waveform_profile'])['profile_id'],rx_split='SPLIT7_2x',
                    tx_split='SPLIT7_2x',grid_bytes=97440,transport_block_bytes=2688,
                    transport_block_bits=21504,application_protocol='HLXAPPV1'),
        provenance={key:descriptor(rx,p) for key,p in files.items()},
        expected_file=dict(file_id=p0.FIXTURE_FILE_ID.hex(),total_chunks=5,
                           original_file_size=p0.FIXTURE_SIZE,sha256=p0.FIXTURE_SHA256),attempts=attempts)
    target=rx/'decoded_tb_receipt.json';write_json(target,receipt);return target


def evaluate(root: Path) -> dict:
    rx=root/'rx';receipt=load(rx/'decoded_tb_receipt.json');entries=[]
    for record in receipt['attempts']:
        i=record['expected_chunk_index']
        actual=(rx/record['decoded_tb']['path']).read_bytes()
        expected=(root/'tx/tb'/f'Packet_{i}.bin').read_bytes()
        wrong=sum((a^b).bit_count() for a,b in zip(actual,expected,strict=True))
        entries.append(dict(chunk_index=i,expected_tb_sha256=p0.sha256_bytes(expected),
            decoded_tb_sha256=p0.sha256_bytes(actual),error_bits=wrong,ber=wrong/(2688*8),
            payload_length=p0.validate_transport_block(actual).header.payload_length))
    if any(x['error_bits'] for x in entries):raise ValueError('per-chunk bit-exact comparison failed')
    recovered=root/'assembly/recovered/application.bin'
    if recovered.read_bytes()!=(root/'tx/fixture.bin').read_bytes():raise ValueError('fixture mismatch')
    report=dict(status='P0_FRESH016_RX7_2X_HOST_ONLY_INTEGRATION_PASS',rf_p0_pass=False,
        evidence_kind=KIND,hardware_accessed=False,tx_reservations=0,
        fixture_bytes=11875,fixture_sha256=p0.sha256_file(recovered),chunks=entries,
        distinct_decoded_tb_hashes=len({x['decoded_tb_sha256'] for x in entries}),
        priming=priming_contract(),synthetic_model=load(CONFIG)['synthetic_model'],
        cold_boot_gate_changed=False,application_reference_used_only_after_decode_and_assembly=True)
    write_json(root/'OFFLINE_INTEGRATION_PASS.json',report);return report


def run(output: Path, matlab: str) -> dict:
    output.mkdir(parents=True,exist_ok=False)
    tx=output/'tx';(tx/'tb').mkdir(parents=True)
    config=load(CONFIG)
    _,measured=p0.build_fixture_transport_blocks()
    (tx/'fixture.bin').write_bytes(p0.generate_fixture())
    for i,raw in enumerate(measured):(tx/'tb'/f'Packet_{i}.bin').write_bytes(raw)
    try:
        print('Generating five distinct application waveforms; no hardware.',flush=True)
        matlab_call('p0_prepare_rx7_sequence',tx,output,'tx_generation',matlab)
        rx=prepare_rx(output,config)
        # Remove original TX input paths throughout decoder and assembler execution.
        # Only this orchestrator knows the quarantine name; neither stage receives it.
        quarantine=output/'tx_inputs_unavailable_during_receive'
        tx.rename(quarantine)
        try:
            print('Decoding synthetic grids with original TX paths unavailable.',flush=True)
            matlab_call('p0_decode_rx7_2x',rx,output,'rx_decode',matlab)
            receipt=build_receipt(rx)
            argv=[sys.executable,'-B',str(REPO/'scripts/helix_p0_rx7_adapter.py'),
                  '--receipt',str(receipt),'--output-directory',str(output/'assembly')]
            with (output/'assembler.stdout').open('x') as out,(output/'assembler.stderr').open('x') as err:
                subprocess.run(argv,cwd=rx,stdout=out,stderr=err,check=True)
            write_json(output/'ISOLATION_CHECK.json',dict(original_tx_paths_unavailable=True,
                decoder_received_only='grid/public PHY/pilots',assembler_received_only='decoded TB receipt/bundle',
                application_reference_available_to_decoder=False,
                separation='separate processes and bundles; not an OS security sandbox'))
        finally:
            quarantine.rename(tx)
        return evaluate(output)
    except Exception as e:
        write_json(output/'FAILED.json',dict(status='OFFLINE_INTEGRATION_FAILED',error=str(e),
                    hardware_accessed=False,tx_reservations=0,rf_p0_pass=False))
        raise


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-directory',type=Path,required=True)
    parser.add_argument('--matlab',default='/usr/local/MATLAB/R2025b/bin/matlab')
    args=parser.parse_args()
    result=run(args.output_directory.resolve(),args.matlab)
    print(json.dumps(result,indent=2))
    return 0

if __name__=='__main__':raise SystemExit(main())

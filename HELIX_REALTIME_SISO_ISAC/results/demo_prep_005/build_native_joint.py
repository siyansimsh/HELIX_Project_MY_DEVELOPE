"""Build the joint-mode (V1) native in a new directory; results/ota_demo_001/native_a2 is only read.

Base: the sources of results/ota_demo_001/native_a2 (P3PDUA_A2 OTA demo, SHA-checked against its
BUILD_RECEIPT), compiled with the same recorded commands, paths moved to the new directory.

The edits are active only when the native config carries joint (schema P3_JOINT_V1; demo_prep_005
--schedule joint writes it). Without it every code path is the native_a2 one.

  p3_session_main.cpp  Session fields joint, joints, current_role; config parsing of joint; the
                       terminal receipt's joint block (schema, number of JOINT bursts)
  tdm_session.hpp      role JOINT (only with joint): copies = sensing copies (64); waits on both the
                       SENSE and the COMM quota; the per-job frame101 check (TDM_SENSING_X, kept for
                       SENSE) is replaced for JOINT by check_camera_wave (encoding receipt path, hash,
                       PASS, chunk, waveform SHA/path/size) plus exactly one waveform (JOINT_ONE_TB);
                       charges 1 SENSE + 1 COMM + 64 grids; persists like SENSE (BURST.json, strict
                       sync) with role JOINT; current_role is set before the burst
  window_census.inc    the census and empty-burst rows take the role from current_role (for SENSE
                       and COMM this equals the former pending_comm inference)

Unchanged: the start-up TDM_FIXED_SENSING_X (frame101 for TDM SENSE), TDM_SENSING_X for SENSE,
V3_TIME_AND_ROLE_BOUNDS, lease / renewal / STOP, RF_RESERVATIONS (role string JOINT, wave SHA).

--control rebuilds with no edit (same commands, new directory) to compare against native_a2.
Host-only build: g++, no board, no RF."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

SUB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SUB / 'src'))
from helix_isac.storage import atomic_json, checked, descriptor, load, sha256  # noqa: E402

BASE = SUB / 'results/ota_demo_001/native_a2'
BASE_BINARY = '0d2d949920e7fffee6625c68457ac983e61b55d6137e73404d2342f765640944'
SCHEMA = 'P3_JOINT_V1'

EDITS = {
    'p3_session_main.cpp': [
        ('    unsigned empty_max=0, empty_run=0; Json empty_list; bool empty_stop=false;\n',
         '    unsigned empty_max=0, empty_run=0; Json empty_list; bool empty_stop=false;\n'
         '    // Joint V1: role JOINT (one camera grid replayed sense_n times), only with config joint.\n'
         '    bool joint=false; unsigned joints=0; std::string current_role;\n'),
        ('            require(empty_max>=1 && empty_max<=1000,"OTA_DEMO_EMPTY_LIMIT");\n'
         '        }\n',
         '            require(empty_max>=1 && empty_max<=1000,"OTA_DEMO_EMPTY_LIMIT");\n'
         '        }\n'
         '        if(config.get_child_optional("joint")) {\n'
         '            require(config.get<std::string>("joint.schema")=="' + SCHEMA + '","JOINT_SCHEMA");\n'
         '            joint=true;\n'
         '        }\n'),
        ('        r.put("ota_demo.empty_bursts_total",S.empty_list.size()); r.add_child("ota_demo.empty_bursts",S.empty_list);}\n',
         '        r.put("ota_demo.empty_bursts_total",S.empty_list.size()); r.add_child("ota_demo.empty_bursts",S.empty_list);}\n'
         '    if(S.joint) {r.put("joint.schema","' + SCHEMA + '"); r.put("joint.bursts",S.joints);}\n'),
    ],
    'tdm_session.hpp': [
        ('    u.put("used.total_grids",s.rf_grids);\n',
         '    u.put("used.total_grids",s.rf_grids);\n'
         '    if(s.joint) u.put("used.joint_bursts",s.joints);\n'),
        ('    const auto& selected=std::next(waves.begin(),chunk)->second;\n',
         '    const auto& selected=std::next(waves.begin(),chunk)->second;\n'
         '    require(job.get<std::string>("role")!="JOINT" || (waves.size()==1 && chunk==0),"JOINT_ONE_TB");\n'),
        ('j.get<std::string>("config_sha256")==s.config_sha && (role=="SENSE" || role=="COMM"),"TDM_JOB_IDENTITY");\n'
         '        const bool sense=role=="SENSE";\n'
         '        s.copies=sense ? s.sense_n : 2;\n'
         '        while ((sense ? s.senses>=s.sense_max : s.comms>=s.comm_max) || s.copies>s.max_grids-s.rf_grids) {\n',
         'j.get<std::string>("config_sha256")==s.config_sha && (role=="SENSE" || role=="COMM" || (s.joint && role=="JOINT")),"TDM_JOB_IDENTITY");\n'
         '        const bool sense=role=="SENSE";\n'
         '        const bool joint=role=="JOINT";\n'
         '        s.copies=(sense || joint) ? s.sense_n : 2;\n'
         '        while (((sense || joint) && s.senses>=s.sense_max) || (!sense && s.comms>=s.comm_max) || s.copies>s.max_grids-s.rf_grids) {\n'),
        ('        if(sense) ++s.senses; else ++s.comms;\n',
         '        if(sense || joint) ++s.senses;\n'
         '        if(!sense) ++s.comms;\n'
         '        if(joint) ++s.joints;\n'),
        ('        s.pending_comm=sense ? fs::path() : dir;\n',
         '        s.pending_comm=(sense || joint) ? fs::path() : dir;\n'
         '        s.current_role=role;\n'),
        ('        if(sense) {\n            campaign_a::exclusive_text(temp,campaign_a::json_text(out));\n',
         '        if(sense || joint) {\n            campaign_a::exclusive_text(temp,campaign_a::json_text(out));\n'),
    ],
    'window_census.inc': [
        ('        Json e; e.put("burst",prior+1); e.put("role",s.pending_comm.empty()?"SENSE":"COMM");\n',
         '        Json e; e.put("burst",prior+1); e.put("role",s.current_role.empty()?(s.pending_comm.empty()?"SENSE":"COMM"):s.current_role);\n'),
        ('census.put("burst",prior+1); census.put("role",s.pending_comm.empty()?"SENSE":"COMM");\n',
         'census.put("burst",prior+1); census.put("role",s.current_role.empty()?(s.pending_comm.empty()?"SENSE":"COMM"):s.current_role);\n'),
    ],
}


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'anchor must occur once: {old[:80]!r}')
    return text.replace(old, new)


def build(dest, control=False):
    base = load(BASE / 'BUILD_RECEIPT.json')
    if sha256(BASE / 'p3_continuous_session') != BASE_BINARY or base['binary']['sha256'] != BASE_BINARY:
        raise ValueError('native_a2 binary differs from its receipt')
    if base.get('physical_mode') != 'PHYSICAL_OTA' or base.get('ota_demo', {}).get('schema') != 'P3_OTA_DEMO_V1':
        raise ValueError('native_a2 is not the OTA demo build')
    dest.mkdir(parents=True, exist_ok=False)
    for pin in base['effective_sources']:
        if Path(pin['path']).parent != BASE:
            raise ValueError('effective source outside native_a2')
        shutil.copyfile(checked(pin), dest / Path(pin['path']).name)
    checked(base['shim'])
    if not control:
        for name, pairs in EDITS.items():
            text = (dest / name).read_text()
            for old, new in pairs:
                text = once(text, old, new)
            (dest / name).write_text(text)
    steps = []
    for i, step in enumerate(base['steps']):
        argv = [a.replace(str(BASE) + '/', str(dest) + '/') for a in step['command']]
        with (dest / f'build_{i}.log').open('x') as log:
            subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=True)
        steps.append(dict(name=step.get('name'), command=argv, returncode=0))
    receipt = dict(status='PASS', tdm_abi=base['tdm_abi'], comm_group_abi=base['comm_group_abi'],
                   continuous_abi=base['continuous_abi'], physical_mode='PHYSICAL_OTA', ota_patch=base['ota_patch'],
                   variant='CONTROL_A2' if control else 'JOINT_V1_A2', image='P3PDUA_A2',
                   binary=descriptor(dest / 'p3_continuous_session'), shim=base['shim'],
                   base=descriptor(BASE / 'BUILD_RECEIPT.json'), base_binary_sha256=BASE_BINARY,
                   effective_sources=[descriptor(p) for p in sorted(dest.iterdir()) if p.suffix in ('.inc', '.cpp', '.hpp')],
                   builder=descriptor(Path(__file__).resolve()), steps=steps,
                   reproduces_base_binary=sha256(dest / 'p3_continuous_session') == BASE_BINARY,
                   ota_demo=base['ota_demo'], hardware_accessed=False, rf_operations=0)
    if not control:
        receipt['joint'] = dict(schema=SCHEMA, config_key='joint.schema', role='JOINT',
                                copies='tdm.sensing_copies', charge='1 SENSE + 1 COMM + sensing_copies grids',
                                waveform_check='check_camera_wave + JOINT_ONE_TB')
    if 'boot_registry' in base:
        receipt.update(boot_registry=base['boot_registry'], boot_header=descriptor(dest / 'p3_boot_profiles.hpp'))
    atomic_json(dest / 'BUILD_RECEIPT.json', receipt)
    return receipt


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('dest', type=Path)
    p.add_argument('--control', action='store_true')
    a = p.parse_args()
    r = build(a.dest.resolve(), a.control)
    print(r['variant'], r['binary']['sha256'], 'reproduces_base', r['reproduces_base_binary'])

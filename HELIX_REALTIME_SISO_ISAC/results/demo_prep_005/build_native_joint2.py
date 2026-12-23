"""Build the Joint V1 native with the authorization binding (native_joint2), in a new directory.

Sources: the same native_a2 sources, the same Joint V1 edits (build_native_joint.EDITS, unchanged) and the
same recorded build commands, plus AUTH_EDITS below. results/ota_demo_001/native_a2, a2_host_001/tdm and
demo_prep_005/native_joint are only read.

AUTH_EDITS (p3_session_main.cpp):
  1. joint_authorization(a): RF_AUTH.json carries a 'joint' block exactly when the native config does,
     and then its schema equals the config's joint.schema (P3_JOINT_V1), tbs_per_burst is 1 and replays
     equals tdm.sensing_copies. Called first in authorize(), before the authorization is consumed or the
     board is touched; refusal code JOINT_AUTH_MISMATCH. The user's decision of 12/23: this corrects the
     authorization record; no other check is added.
  2. Loopback only: an OFFLINE_SHIM config that carries an 'authorization' pin (a rehearsal record, never
     written by the ordinary Host) gets the same joint_authorization check, so the refusal can be tested
     without a board. An OFFLINE_SHIM config without it runs exactly as before.
  3. --physical accepts PHYSICAL_CONDUCTED as well as PHYSICAL_OTA. The RF environment check in
     authorize() is chosen by mode, each branch copied verbatim from its existing native:
       PHYSICAL_OTA        ota_demo_001/native_a2 (OTA, wiring same boot, boot gate SHA, 0 dB, antennas,
                           no amplifier)
       PHYSICAL_CONDUCTED  a2_host_001/tdm (CONDUCTED, total attenuation 10 dB, no antenna or amplifier)
     The preload refusal and hardware_accessed follow 'not OFFLINE_SHIM', as in both existing natives.
Host-only build: g++, no board, no RF."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_native_joint as j1  # noqa: E402
from helix_isac.storage import atomic_json, checked, descriptor, load, sha256  # noqa: E402

CONDUCTED = j1.SUB / 'results/a2_host_001/tdm/p3_session_main.cpp'
CONDUCTED_ENV = ('                a.get<std::string>("rf_environment")=="CONDUCTED"&&\n'
                 '                a.get<int>("total_attenuation_db")==10&&!a.get<bool>("antenna_or_amplifier_connected")&&\n')
OTA_ENV = ('                a.get<std::string>("rf_environment")=="OTA"&&\n'
           '                a.get<bool>("confirmations.ota_wiring_same_boot")&&\n'
           '                a.get<std::string>("boot_gate.sha256")==config.get<std::string>("boot_gate.sha256")&&\n'
           '                a.get<int>("external_attenuation_db")==0&&a.get<bool>("antenna_or_amplifier_connected")&&!a.get<bool>("external_amplifier")&&\n')

VARIANT = 'JOINT_V1_A2_AUTH'

AUTH_EDITS = [
    ('        require((cli_mode=="--physical"&&mode=="PHYSICAL_OTA")||(cli_mode=="--offline-shim"&&mode=="OFFLINE_SHIM"),\n',
     '        require((cli_mode=="--physical"&&(mode=="PHYSICAL_OTA"||mode=="PHYSICAL_CONDUCTED"))||(cli_mode=="--offline-shim"&&mode=="OFFLINE_SHIM"),\n'),
    ('        if(mode=="PHYSICAL_OTA")\n            require(std::getenv("LD_PRELOAD")==nullptr',
     '        if(mode!="OFFLINE_SHIM")\n            require(std::getenv("LD_PRELOAD")==nullptr'),
    ('        if(mode=="PHYSICAL_OTA")authorize();\n    }\n',
     '        if(mode!="OFFLINE_SHIM")authorize();\n'
     '        // Loopback only: a rehearsal config may pin an authorization record; only its joint binding is checked.\n'
     '        else if(config.get_child_optional("authorization")){\n'
     '            const fs::path shim_auth=config.get<std::string>("authorization.path");\n'
     '            campaign_a::check_hash(shim_auth,config.get<std::string>("authorization.sha256"));\n'
     '            joint_authorization(campaign_a::read_json(shim_auth));\n'
     '        }\n'
     '    }\n'
     '    // Joint V1: RF_AUTH records P3_JOINT_V1 exactly when this config carries joint, with the same grant.\n'
     '    void joint_authorization(const Json& a){\n'
     '        const bool granted=bool(a.get_child_optional("joint"));\n'
     '        require(granted==joint,"JOINT_AUTH_MISMATCH");\n'
     '        if(joint) require(a.get<std::string>("joint.schema")==config.get<std::string>("joint.schema") &&\n'
     '                          a.get<unsigned>("joint.tbs_per_burst")==1 && a.get<unsigned>("joint.replays")==sense_n,\n'
     '                          "JOINT_AUTH_MISMATCH");\n'
     '    }\n'),
    ('        const auto a=campaign_a::read_json(auth_path);\n',
     '        const auto a=campaign_a::read_json(auth_path);\n'
     '        joint_authorization(a);\n'),
    (OTA_ENV,
     '                (mode=="PHYSICAL_OTA" ? (\n'
     '                a.get<std::string>("rf_environment")=="OTA"&&\n'
     '                a.get<bool>("confirmations.ota_wiring_same_boot")&&\n'
     '                a.get<std::string>("boot_gate.sha256")==config.get<std::string>("boot_gate.sha256")&&\n'
     '                a.get<int>("external_attenuation_db")==0&&a.get<bool>("antenna_or_amplifier_connected")&&!a.get<bool>("external_amplifier")\n'
     '                ) : (\n'
     '                a.get<std::string>("rf_environment")=="CONDUCTED"&&\n'
     '                a.get<int>("total_attenuation_db")==10&&!a.get<bool>("antenna_or_amplifier_connected")\n'
     '                ))&&\n'),
    ('    r.put("hardware_accessed",S.mode=="PHYSICAL_OTA");',
     '    r.put("hardware_accessed",S.mode!="OFFLINE_SHIM");'),
]


def build(dest):
    base = load(j1.BASE / 'BUILD_RECEIPT.json')
    if sha256(j1.BASE / 'p3_continuous_session') != j1.BASE_BINARY or base['binary']['sha256'] != j1.BASE_BINARY:
        raise ValueError('native_a2 binary differs from its receipt')
    if base.get('physical_mode') != 'PHYSICAL_OTA' or base.get('ota_demo', {}).get('schema') != 'P3_OTA_DEMO_V1':
        raise ValueError('native_a2 is not the OTA demo build')
    if CONDUCTED.read_text().count(CONDUCTED_ENV) != 1:
        raise ValueError('conducted environment check differs from a2_host_001/tdm')
    dest.mkdir(parents=True, exist_ok=False)
    for pin in base['effective_sources']:
        if Path(pin['path']).parent != j1.BASE:
            raise ValueError('effective source outside native_a2')
        shutil.copyfile(checked(pin), dest / Path(pin['path']).name)
    checked(base['shim'])
    for name, pairs in j1.EDITS.items():
        text = (dest / name).read_text()
        for old, new in pairs:
            text = j1.once(text, old, new)
        if name == 'p3_session_main.cpp':
            for old, new in AUTH_EDITS:
                text = j1.once(text, old, new)
        (dest / name).write_text(text)
    steps = []
    for i, step in enumerate(base['steps']):
        argv = [a.replace(str(j1.BASE) + '/', str(dest) + '/') for a in step['command']]
        with (dest / f'build_{i}.log').open('x') as log:
            subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=True)
        steps.append(dict(name=step.get('name'), command=argv, returncode=0))
    receipt = dict(status='PASS', tdm_abi=base['tdm_abi'], comm_group_abi=base['comm_group_abi'],
                   continuous_abi=base['continuous_abi'], physical_mode='PHYSICAL_OTA',
                   physical_modes=['PHYSICAL_OTA', 'PHYSICAL_CONDUCTED'], ota_patch=base['ota_patch'],
                   variant=VARIANT, image='P3PDUA_A2',
                   binary=descriptor(dest / 'p3_continuous_session'), shim=base['shim'],
                   base=descriptor(j1.BASE / 'BUILD_RECEIPT.json'), base_binary_sha256=j1.BASE_BINARY,
                   conducted_environment_source=descriptor(CONDUCTED),
                   effective_sources=[descriptor(p) for p in sorted(dest.iterdir()) if p.suffix in ('.inc', '.cpp', '.hpp')],
                   builder=descriptor(Path(__file__).resolve()), joint_edits=descriptor(Path(j1.__file__).resolve()),
                   steps=steps, ota_demo=base['ota_demo'], hardware_accessed=False, rf_operations=0)
    receipt['joint'] = dict(schema=j1.SCHEMA, config_key='joint.schema', role='JOINT',
                            copies='tdm.sensing_copies', charge='1 SENSE + 1 COMM + sensing_copies grids',
                            waveform_check='check_camera_wave + JOINT_ONE_TB',
                            authorization=dict(key='joint', fields=['schema', 'tbs_per_burst', 'replays'],
                                               refusal='JOINT_AUTH_MISMATCH', shim_rehearsal_check=True))
    if 'boot_registry' in base:
        receipt.update(boot_registry=base['boot_registry'], boot_header=descriptor(dest / 'p3_boot_profiles.hpp'))
    atomic_json(dest / 'BUILD_RECEIPT.json', receipt)
    return receipt


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('dest', type=Path)
    a = p.parse_args()
    r = build(a.dest.resolve())
    print(r['variant'], r['binary']['sha256'])

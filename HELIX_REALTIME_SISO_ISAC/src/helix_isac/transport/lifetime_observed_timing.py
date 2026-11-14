"""Rebase the verified bounded policy to the new outer core hierarchy only."""
import csv
import difflib
import fcntl
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from ..storage import PROJECT,load,checked,descriptor,atomic_bytes,atomic_json
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop
from .synthesis import tcl_prologue,TOOLROOT
from .legacy_lifetime_timing import logical_edif
from .lifetime_observed_synthesis import OBSERVATIONS


def run(root,*,entry,started_ns,standby=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    source=source_identity();pins=[];failure=None;tool=None
    try:
        owner.archive(source);archive=root/'source_archive';constraints=archive/'src/helix_isac/transport/constraints'
        accepted=PROJECT/'results/lifetime_observed_validation_001/ACCEPTED_SYNTHESIS.json';pins.append(descriptor(accepted))
        binding=load(accepted);qa=load(checked(binding['qa']));pins.extend([binding['qa'],qa['dcp']]);dcp=checked(qa['dcp'])
        assert qa['all_negative_endpoints_match_prior_after_core_prefix'] and qa['raw_failing_paths']==44
        with zipfile.ZipFile(dcp) as z:assert ET.fromstring(z.read('dcp.xml')).find('Top').get('Name')=='legacy_lifetime_observed_assembly'
        copied=root/'INPUT.dcp';atomic_bytes(copied,dcp.read_bytes());pins.append(descriptor(copied))
        prior=PROJECT/'results/legacy_lifetime_timing_review_005'
        old=prior/'DERIVED_SCOPED_POLICY.tcl';pins.append(descriptor(old))
        oldreset=constraints/'legacy_lifetime_reset_policy.tcl';pins.append(descriptor(oldreset))
        reset=oldreset.read_text().replace('core/sm/','core/core/sm/').replace('{udp_release/','{core/udp_release/')
        reset=reset.replace('lf_exact_cell reset_launch_reg_inv','lf_exact_cell core/reset_launch_reg_inv').replace('format {%s_release/','format {core/%s_release/')
        resetpath=root/'DERIVED_RESET_POLICY.tcl';atomic_bytes(resetpath,reset.encode());pins.append(descriptor(resetpath))
        policy=old.read_text().replace('ne "legacy_lifetime_cdc_assembly"','ne "legacy_lifetime_observed_assembly"').replace('core/sm/','core/core/sm/')
        oldsource='source {'+str(prior/'source_archive/src/helix_isac/transport/constraints/legacy_lifetime_reset_policy.tcl')+'}'
        assert policy.count(oldsource)==1;policy=policy.replace(oldsource,'source {'+str(resetpath)+'}')
        assert policy.endswith('close_design\nexit 0\n')
        policy=policy.removesuffix('close_design\nexit 0\n') # Caller owns final reports/exit.
        policypath=root/'DERIVED_SCOPED_POLICY.tcl';atomic_bytes(policypath,policy.encode());pins.append(descriptor(policypath))
        diff=root/'SCOPED_POLICY.diff';atomic_bytes(diff,''.join(difflib.unified_diff(old.read_text().splitlines(True),policy.splitlines(True),fromfile=str(old),tofile=str(policypath))).encode());pins.append(descriptor(diff))
        inventory_source=constraints/'legacy_lifetime_inventory.tcl';pins.append(descriptor(inventory_source))
        inventory=inventory_source.read_text().replace(' reset_launch_reg_inv\n',' core/reset_launch_reg_inv\n').replace(' lifetime/',' core/lifetime/')
        for domain in ['udp','rx','rf']:inventory=inventory.replace('{'+domain+'_release/','{core/'+domain+'_release/')
        inventory=inventory.replace('{core/sm/','{core/core/sm/')
        inventorypath=root/'DERIVED_INVENTORY.tcl';atomic_bytes(inventorypath,inventory.encode());pins.append(descriptor(inventorypath))
        helper_source=constraints/'legacy_sm_inventory.tcl';pins.append(descriptor(helper_source))
        helpers=root/'SM_HELPERS.tcl';atomic_bytes(helpers,helper_source.read_text().split('helix_phase before_inventory\n')[0].encode());pins.append(descriptor(helpers))
        before=checked(qa['prior_negative_endpoints']);oldpairs=list(csv.DictReader(before.open(),delimiter='\t'))
        expected=root/'EXPECTED_ENDPOINTS.tcl'
        atomic_bytes(expected,('set lf_expected_failures {\n'+''.join(' {{core/'+r['start_pin']+'} {core/'+r['end_pin']+'}}\n' for r in oldpairs)+'}\n').encode());pins.append(descriptor(expected))
        body=tcl_prologue(root,owner.epoch)+f'set root {{{root}}}\nopen_checkpoint {{{copied}}}\nhelix_after_read\n'
        body+=f'set sm_verified_top legacy_lifetime_observed_assembly\nsource {{{helpers}}}\nsource {{{expected}}}\nsource {{{inventorypath}}}\nsource {{{policypath}}}\n'
        body+=OBSERVATIONS+'\nhelix_phase complete\n'
        script=root/'review.tcl';atomic_bytes(script,body.encode());pins.append(descriptor(script))
        atomic_json(root/'INPUT_BINDING.json',dict(synthesis=binding['qa'],input_dcp=qa['dcp'],copy=descriptor(copied),
            prior_policy=descriptor(old),policy=descriptor(policypath),reset_policy=descriptor(resetpath),diff=descriptor(diff),
            scope='same checked cells/INIT/direct arcs, add core/ hierarchy; no HWE path exceptions or CDC waivers',original_p3_input=False))
        launcher=descriptor(TOOLROOT/'bin/vivado');binary=descriptor(TOOLROOT/'bin/unwrapped/lnx64.o/vivado');pins.extend([launcher,binary])
        folder=root/'tool';folder.mkdir();argv=[launcher['path'],'-mode','batch','-nolog','-nojournal','-source',str(script)]
        atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root),explicit_child_environment=True,license_file='/home/lab609/.Xilinx/Xilinx.lic'))
        for pin in pins:checked(pin)
        owner.progress('NEW_MODEL_DCP_BOUNDED_POLICY')
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root,env=dict(os.environ,XILINXD_LICENSE_FILE='/home/lab609/.Xilinx/Xilinx.lic'),stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='NEW_OBSERVED_MODEL_DCP_REVIEW',hardware_accessed=False)
                assert record['process_identity'];registry=PROJECT/f'state/runtime/PROCESS_OBSERVED_REVIEW_{child.pid}_{owner.epoch}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            code=child.wait();publish_terminal(record,registry,returncode=code)
        tool=dict(returncode=code,command=descriptor(folder/'COMMAND.json'),process=descriptor(folder/'PROCESS.json'),terminal=descriptor(folder/'PROCESS_TERMINAL.json'),stdout=descriptor(folder/'stdout'),stderr=descriptor(folder/'stderr'))
        if requested_stop(root,owner.epoch):raise InterruptedError('model review stopped')
        assert code==0 and not re.search(r'(^|\n)ERROR:',(folder/'stdout').read_text())
        def table(name):return list(csv.DictReader((root/name).open(),delimiter='\t'))
        assert len(table('FAILING_PATHS_BEFORE.tsv'))==44 and table('FAILING_PATHS_AFTER.tsv')==[]
        assert (root/'CELL_INVENTORY_BEFORE.tsv').read_bytes()==(root/'CELL_INVENTORY_AFTER.tsv').read_bytes()==(root/'CELL_INVENTORY_REVIEWED.tsv').read_bytes()
        assert logical_edif((root/'NETLIST_BEFORE.edf').read_text())==logical_edif((root/'NETLIST_AFTER.edf').read_text())
        gray=table('BOUNDED_GRAY_PATHS.tsv');stages=table('RECEIVING_STAGE_PATHS.tsv');resets=table('RESET_EXCEPTIONS.tsv');udp=table('UDP_RESET_PATHS_LEFT_TIMED.tsv')
        assert (len(gray),len(stages),len(resets),len(udp))==(36,105,4,2)
        assert all(float(row['slack_ns'])>=0 and float(row['requirement_ns'])>0 for row in gray+stages+udp)
        assert 'event_source/' not in (root/'APPLIED_CONSTRAINTS.xdc').read_text()
        events=[line.split() for line in (root/'EVENT_TIMING.tsv').read_text().splitlines()[1:]]
        assert len(events)==200 and all(row[3]==row[4]=='udp_model' and float(row[-1])>0 for row in events)
        lines=(root/'TIMING_REVIEWED.rpt').read_text().splitlines();i=next(i for i,s in enumerate(lines) if 'WNS(ns)' in s and 'TNS Failing Endpoints' in s)
        values=lines[i+2].split();assert float(values[0])>=0 and int(values[2])==0
        for pin in pins:checked(pin)
        assert source_identity()==source
        atomic_json(root/'LIFETIME_OBSERVED_TIMING_QA.json',dict(status='PASS_SCOPED_NEW_OBSERVED_MODEL_TIMING_PHYSICAL_UNQUALIFIED',
            wns_ns=float(values[0]),failing_paths_before=44,failing_paths_after=0,bounded_gray_bits=36,receiving_stage_paths=105,
            async_clr_cuts=4,same_clock_udp_reset_paths_left_timed=2,hwe_timed_paths=200,hwe_paths_cut=False,
            hwe_input_min_slack_ns=min(float(row[-1]) for row in events if row[0]=='EVENT_INPUT'),
            hwe_output_min_slack_ns=min(float(row[-1]) for row in events if row[0]=='EVENT_OUTPUT'),
            logical_netlist_and_cell_properties_unchanged=True,reviewed_dcp=descriptor(root/'candidate_reviewed.dcp'),
            reports=[descriptor(p) for p in sorted(root.iterdir()) if p.suffix in ['.rpt','.tsv','.xdc','.diff']],
            original_p3_input=False,new_synthesis_runs=0,physical_clock_reset_io_or_pnr_qualified=False,hardware_accessed=False,rf_operations=0))
    except BaseException as error:failure=f'{type(error).__name__}: {error}'
    finally:
        stopped=requested_stop(root,owner.epoch);status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS'
        atomic_json(root/'RECEIPT.json',dict(status=status,failure=failure,pins=pins,tool=tool,source_count=len(source),
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            owned_processes_after=owner.others(),p3_dcp_opened=False,new_synthesis_runs=0,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        if not failure:atomic_json(PROJECT/'results/lifetime_observed_validation_001/ACCEPTED_TIMING.json',dict(status='ACCEPTED_SCOPED_OBSERVED_MODEL_TIMING',receipt=descriptor(root/'RECEIPT.json'),qa=descriptor(root/'LIFETIME_OBSERVED_TIMING_QA.json')))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)

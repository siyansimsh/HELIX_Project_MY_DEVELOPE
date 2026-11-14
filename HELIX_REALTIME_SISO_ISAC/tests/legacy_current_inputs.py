"""Retain pinned historical inputs and require fresh current-source executions.

Historical QA and timing remain historical. A changed SM file can only pass via
its own complete fresh execution context, never via an unrelated model's PASS.
"""
from pathlib import Path
from helix_isac.storage import PROJECT,checked,load

QUALIFICATION = {'path': '/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/legacy_sm_requalification_001/QUALIFICATION_MATRIX_001.json', 'size_bytes': 211597, 'sha256': 'a74748b0af186da5d89ce34869326648b8450a71bbc6a8ed0cffa9436e846ec2'}
CHANGED = 'src/helix_isac/transport/rtl/stream_manager_cdc_candidate.sv'
PATCH = (b'\t\t// AXI R0 exposes the entire status halfword. Reserved bits have no\n'
         b'\t\t// producers; define them instead of returning Z to the C handler.\n'
         b"\t\tassign control_i[C_S00_AXI_DATA_WIDTH/2-1:2] = '0;\n")
CONTEXTS = dict(duplex=4,control=7,return_tx=7,faults=7,assembly_behavior=7,assembly_mapping=1)


def require(value, message):
    if not value:
        raise ValueError(message)


def verify_current_inputs(historical_pin, flow):
    matrix=load(checked(QUALIFICATION))
    require(matrix['status']=='PASS_SIX_FRESH_EXECUTION_CONTEXTS_CURRENT_RESERVED_STATUS_FIX','qualification incomplete')
    require(len(matrix['cases'])==6,'qualification context count')
    # The caller still reads the original historical result, including failures.
    selected=[r for r in matrix['cases'] if r['flow']==('return' if flow=='return_tx' else flow)]
    require(len(selected)==1,'missing or ambiguous execution context')
    row=selected[0]
    require(row['historical_receipt']==historical_pin,'historical receipt identity changed')
    old=load(checked(historical_pin));fresh=load(checked(row['fresh_receipt']))
    require(fresh['status']=='PASS','fresh execution not PASS')
    require(fresh['oracle']==row['fresh_oracle'],'fresh oracle differs')
    qa=load(checked(fresh['oracle']))
    require('PASS' in qa['status'] and not qa['hardware_accessed'],'fresh oracle scope')
    require(not fresh['hardware_accessed'] and fresh['rf_operations']==0,'unexpected hardware scope')
    require(len(fresh['commands'])==CONTEXTS[flow],'incomplete tool execution')
    for command in fresh['commands']:
        require(command['returncode']==0,'fresh command failed')
        process=load(checked(command['process']));terminal=load(checked(command['terminal']))
        require(process['process_identity']==terminal['process_identity'],'tool wait identity differs')
        require(terminal['observed_terminal'] and terminal['returncode']==0,'tool wait absent or failed')
        for key in ['command','stdout','stderr']:
            checked(command[key])
    process=load(checked(row['fresh_runner_process']));terminal=load(checked(row['fresh_runner_terminal']))
    require(process['process_identity']==terminal['process_identity'],'runner wait identity differs')
    require(terminal['observed_terminal'] and terminal['returncode']==0,'runner not complete')
    require(load(checked(row['fresh_runner_outcome']))['status']=='PASS','runner outcome not PASS')
    if flow!='assembly_mapping':
        checked(fresh['simulation_kernel'])
        if flow!='duplex':
            checked(fresh['binary'])
    oldroot=Path(row['historical_archive_root']);freshroot=Path(row['fresh_archive_root'])
    oldfiles={};freshfiles={}
    for pin in old['compile_inputs']:
        path=checked(pin)
        if path.is_relative_to(oldroot):
            oldfiles[str(path.relative_to(oldroot))]=pin
    for pin in fresh['compile_inputs']:
        path=checked(pin)
        if path.is_relative_to(freshroot):
            relative=str(path.relative_to(freshroot));freshfiles[relative]=pin
            require(path.read_bytes()==(PROJECT/relative).read_bytes(),'fresh compiled source differs: '+relative)
    require(freshfiles==row['fresh_current_inputs'],'fresh compile inputs differ from qualified context')
    require(set(oldfiles)<=set(freshfiles),'historical compiled source omitted')
    require(CHANGED in oldfiles and CHANGED in freshfiles,'SM not compiled in this context')
    differences=[]
    for relative,pin in oldfiles.items():
        before=checked(pin).read_bytes();after=checked(freshfiles[relative]).read_bytes()
        if before!=after:
            require(relative==CHANGED,'unqualified source change: '+relative)
            require(after.count(PATCH)==1 and after.replace(PATCH,b'',1)==before,'SM delta is not the reserved-bit assignment')
            differences.append(relative)
    require(differences==[CHANGED] and row['changed_paths']==differences,'source transition differs')
    require(old['status']==row['historical_status_preserved'],'historical status changed')
    return row

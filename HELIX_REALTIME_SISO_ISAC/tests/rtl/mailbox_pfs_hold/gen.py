"""Generate the PFS-hold / running-RF mailbox ordering testbench and plan.

The bench is derived from Codex's archived mail_baseline001.sv (read-only,
SHA-pinned) by exact single-occurrence substitutions, the same method Codex
used.  New parameters:

  PFS_HOLD  1: PFS local_owner_fault input tied low, so PFS permit/run stay
               valid for the whole probe (only the TX-local veto protects).
  RUN_RF    1: DAC/RF clock keeps running across the mailbox action.  The RF
               edge grid is placed at action + PHASE_PS + k*4069 ps.
  PRE       number of running RF edges before the action edge (RUN_RF only).
  VETO_PS   flight from CTRL owner-fault C edge to the RAM write enables
               (forces dut.write_blocked); 0 keeps the native FDPE model.
  ACT_OFF   expected ps from fire_bus's first CTRL negedge to the action edge.

Every case keeps the archived identity/payload checks.  Post-veto events are
reported, not fatal, so counterexamples are collected.
"""
import sys
from itertools import product
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CODEX_PLAN, RESULT_ROOT, checked, desc, load, write_json

T_RF = 4069
CORNERS = {  # first-stage Q->D flights (ps), veto flight (ps) from routed measurements
    'fast': dict(PEER=2287, FLIGHT=2348, VETO_PS=1876),
    'slow': dict(PEER=4678, FLIGHT=4752, VETO_PS=2873),
}
# Diagnostic only: first-stage flights after Codex's two 4.069 ns datapath-only
# budgets were trial-routed on a copy (tx_first_hop_branches_001, bounded_after,
# Fast min / Slow max).  Not an adopted design state.
CORNERS_BOUNDED = {
    'fast': dict(PEER=467, FLIGHT=84, VETO_PS=1876),
    'slow': dict(PEER=962, FLIGHT=198, VETO_PS=2873),
}


def sub(text, old, new):
    n = text.count(old)
    if n != 1:
        raise RuntimeError(f'expected one occurrence, found {n}: {old[:80]!r}')
    return text.replace(old, new)


def bench_text(base: str) -> str:
    t = base.split('module mail_0;', 1)[0]
    t = sub(t, 'KIND=0,HOLD_CTRL=0,COLLIDE=0)',
            'KIND=0,HOLD_CTRL=0,COLLIDE=0,PFS_HOLD=0,RUN_RF=0,PRE=1,PHASE_PS=1000,VETO_PS=0,ACT_OFF=3200)')
    t = sub(t, '.local_owner_fault(owner_fault)', '.local_owner_fault(PFS_HOLD ? 1\'b0 : owner_fault)')
    # Veto flight overlay: CTRL owner-fault edge -> write_blocked at the RAM enables.
    t = sub(t, 'generate if(PEER>0)begin',
            'wire #(VETO_PS) veto_at_pin=dut.ctrl_owner_fault;\n'
            'generate if(VETO_PS>0)begin\n initial force dut.write_blocked=veto_at_pin;\nend endgenerate\n'
            'generate if(PEER>0)begin')
    # Full per-edge ledger from probe start (also before the action edge).
    t = sub(t, 'always @(posedge rf) if(probing)begin\n if(action_at && pfs_run',
            'reg rf_running=0; time act_pred=0,rf_start=0,t_neg=0; integer ledger_edges=0;\n'
            'always @(posedge rf) if(probing)begin\n'
            ' ledger_edges++;\n'
            ' $display("LEDGER id=%0d t=%0d w=%0d wbank=%0d addr=%0d pub=%0d pbank=%0d seq=%0d out=%0d reply=%0d grant_bit=%0d '
            'veto=%0d fault_edge=%0d rf_owner=%0d peer=%0d axis=%0d pfs=%0d sealed=%0d published=%0d writes=%0d pubs=%0d",'
            'ID,$time,dut.bank_write,dut.buffer.write_enable,dut.buffer.memory_write_address,dut.grid_commit,dut.publish_bank,'
            '`B.reply[64:1],read_valid&&consume,`B.rf_reply,`B.reply[193],dut.write_blocked,dut.rf_fault_on_edge,dut.rf_owner_fault,'
            '`C.rf_peer_fault,axis_n,pfs_run&&pfs_permit,dut.buffer.sealed,dut.buffer.published,writes,pubs);\n'
            ' if(action_at && pfs_run')
    old_probe = (' probing=1;offer=1;consume=1;\n fork\n  begin fire_bus();end\n  begin\n'
                 '   wait(action_at!=0);#(START_PS);\n   repeat(6)tick();ctrl_on=1;\n   repeat(36)tick();\n  end\n join\n')
    new_probe = (' probing=1;offer=1;consume=1;\n'
                 ' if(RUN_RF)begin\n'
                 '  if(!COLLIDE)@(negedge ctrl);\n'
                 '  t_neg=(($time/6400)+1)*6400; act_pred=t_neg+ACT_OFF;\n'
                 '  rf_start=act_pred+PHASE_PS-PRE*4069;\n'
                 '  while(rf_start<=$time)rf_start=rf_start+4069;\n'
                 '  rf_running=1;\n'
                 '  fork\n'
                 '   begin #(rf_start-$time); while(rf_running)tick(); end\n'
                 '   begin fire_bus();end\n'
                 '   begin wait(action_at!=0);#(START_PS);#(6*4069);ctrl_on=1;#(36*4069);rf_running=0;end\n'
                 '  join\n'
                 ' end else begin\n'
                 '  fork\n   begin fire_bus();end\n   begin\n'
                 '    wait(action_at!=0);#(START_PS);\n    repeat(6)tick();ctrl_on=1;\n    repeat(36)tick();\n   end\n  join\n'
                 ' end\n')
    t = sub(t, old_probe, new_probe)
    # Integrity stays fatal; verdict outcomes are reported for the Python review.
    t = sub(t, ' if(!action_seen||!close_at||!clamp||!first_rf||new_grants||after_stop_w||after_stop_pub||after_clamp_out)'
               '$fatal(1,"invalid verdict or post-local event id=%0d action=%0d close=%0d clamp=%0d post=%0d/%0d",'
               'ID,action_seen,close_at,clamp,after_stop_w,after_stop_pub);\n',
            ' if(!action_seen||!first_rf)$fatal(1,"integrity: no action or RF edge id=%0d",ID);\n'
            ' if(RUN_RF && !COLLIDE && action_at!=act_pred)$fatal(1,"phase anchor mismatch id=%0d %0d!=%0d",ID,action_at,act_pred);\n')
    t = sub(t, ' if(COLLIDE && KIND!=2 && (!denied||grants!=BANK||pubs!=BANK))$fatal(1,"same-edge invalid-read escaped id=%0d",ID);\n',
            ' $display("EXTRA id=%0d pfs_hold=%0d run_rf=%0d phase=%0d pre=%0d veto_ps=%0d flight=%0d act_pred=%0d rf_start=%0d '
            'first_d=%0d pubs=%0d writes=%0d outputs=%0d ledger=%0d fault_sample=%0d veto_sample=%0d clamp_sample=%0d",'
            'ID,PFS_HOLD,RUN_RF,PHASE_PS,PRE,VETO_PS,FLIGHT,act_pred,rf_start,first_d,pubs,writes,outputs,ledger_edges,'
            'fault_sample,veto_sample,clamp_sample);\n')
    t = sub(t, '$display("PASS_NATIVE_MAIL")', '$display("PASS_NATIVE_MAIL")') if 'PASS_NATIVE_MAIL' in t else t
    return t


def cases(CORNERS=CORNERS):
    out = []
    # Main matrix: PFS held valid, RF running.  KIND 1 cancel register write,
    # 2 malformed write (SLVERR error), 3 invalid read (SLVERR error), 4 valid opcode-3 cancel.
    for kind, bank, state, corner, phase_sel, hold in product((1, 2, 3, 4), (0, 1), ('s0', 's1', 's2', 's3', 's4', 'collide'),
                                                         ('fast', 'slow'), range(4), (0, 1)):
        c = CORNERS[corner]
        steps = 0 if state == 'collide' else int(state[1])
        # Four RF-edge phases per corner: around D arrival of the mailbox first stage
        # and around the veto arrival at the RAM enables (CTRL edge +6400 + VETO).
        anchors = [c['PEER'] - 300, c['PEER'] + 300, 6400 + c['VETO_PS'] - 300, 6400 + c['VETO_PS'] + 300]
        phase = anchors[phase_sel] % T_RF or T_RF
        out.append(dict(KIND=kind, BANK=bank, STEPS=steps, COLLIDE=int(state == 'collide'), HOLD_CTRL=hold,
                        PEER=c['PEER'], FLIGHT=c['FLIGHT'], VETO_PS=c['VETO_PS'], PFS_HOLD=1, RUN_RF=1, PRE=1,
                        PHASE_PS=phase, START_PS=3200, corner=corner, state=state, phase_sel=phase_sel))
    # Stopped-RF control (Codex geometry) with PFS held: 4 kinds x 2 banks x 3 states x 2 corners.
    for kind, bank, state, corner in product((1, 2, 3, 4), (0, 1), ('s0', 's4', 'collide'), ('fast', 'slow')):
        c = CORNERS[corner]
        out.append(dict(KIND=kind, BANK=bank, STEPS=0 if state == 'collide' else int(state[1]), COLLIDE=int(state == 'collide'),
                        HOLD_CTRL=0, PEER=c['PEER'], FLIGHT=c['FLIGHT'], VETO_PS=c['VETO_PS'], PFS_HOLD=1, RUN_RF=0, PRE=1,
                        PHASE_PS=1000, START_PS=3200, corner=corner, state=state, phase_sel=-1))
    return out


SV_PARAMS = ('KIND', 'BANK', 'STEPS', 'HOLD_CTRL', 'COLLIDE', 'PEER', 'FLIGHT', 'START_PS', 'PFS_HOLD', 'RUN_RF', 'PRE',
             'PHASE_PS', 'VETO_PS', 'ACT_OFF')


def build(tag, selected, act_off, group_size=8):
    codex = load(CODEX_PLAN)
    base = checked(codex['bench']).read_text()
    text = bench_text(base)
    root = RESULT_ROOT / tag
    src = root / 'src'; src.mkdir(parents=True, exist_ok=False)
    groups = []
    for gi in range(0, len(selected), group_size):
        n = gi // group_size; batch = selected[gi:gi + group_size]; top = f'mpfs_{n}'
        text += f'\nmodule {top};wire [{len(batch) - 1}:0] done;\n'
        for j, c in enumerate(batch):
            c['ID'] = gi + j; c['ACT_OFF'] = act_off[c['KIND']]
            text += 'profile_order_case #(.ID(%d),' % c['ID'] + ','.join(f'.{k}({c[k]})' for k in SV_PARAMS) + f') c{j}(done[{j}]);\n'
        text += ('initial begin wait(&done);$display("PASS_NATIVE_MAIL");$finish;end\n'
                 'initial begin #175000000;$fatal(1,"mail timeout");end\nendmodule\n')
        groups.append(top)
    text += '\n`undef G\n`undef B\n`undef C\n'
    tb = src / 'tb_mailbox_pfs_hold.sv'; tb.write_text(text)
    cmds = codex['commands']
    hdl, comp, elab, sim = cmds[0], cmds[1], cmds[2], cmds[3]
    plan_cmds = [dict(name='register_slaves', argv=hdl['argv'], timeout=200),
                 dict(name='compile', argv=comp['argv'][:-1] + [str(tb)], timeout=300)]
    for n, top in enumerate(groups):
        plan_cmds.append(dict(name=f'elaborate_{n}', argv=[a.replace('mail_0', top) for a in elab['argv']], timeout=600))
        plan_cmds.append(dict(name=f'simulate_{n}', argv=[a.replace('mail_0', top) for a in sim['argv']], timeout=1200))
    plan = dict(tag=tag, codex_plan=desc(CODEX_PLAN), base_bench=codex['bench'], bench=desc(tb), generator=desc(Path(__file__)),
                cases=selected, groups=groups, group_size=group_size, commands=plan_cmds, corners=CORNERS, rf_period_ps=T_RF,
                act_off=act_off, routed=codex['routed'], hardware_accessed=False, rf_operations=0)
    write_json(src / 'PLAN.json', plan)
    return plan


if __name__ == '__main__':
    import json
    tag = sys.argv[1]
    act = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    act_off = {k: int(act.get(str(k), 3200)) for k in (1, 2, 3, 4)}
    # 'rebuild*' tags use first-stage / veto flights measured on rtl_rebuild_004 final.dcp
    # (written by the review step to rtl_rebuild_004_review_002/ITEM7_CORNERS.json).
    rebuild = RESULT_ROOT.parent / 'ps_board_113_integrated_rtl_rebuild_004_review_002/ITEM7_CORNERS.json'
    CORNERS_REBUILD = json.loads(rebuild.read_text())['corners'] if tag.startswith('rebuild') else None
    allc = cases(CORNERS_BOUNDED if tag.startswith('bounded') else CORNERS_REBUILD if tag.startswith('rebuild') else CORNERS)
    if tag.startswith('smoke'):
        pick = [c for c in allc if c['RUN_RF'] and c['BANK'] == 0 and c['state'] == 's0' and c['corner'] == 'fast'
                and c['phase_sel'] == 0 and c['HOLD_CTRL'] == 0]
        pick += [c for c in allc if c['RUN_RF'] and c['KIND'] == 3 and c['BANK'] == 1 and c['state'] == 'collide'
                 and c['corner'] == 'slow' and c['phase_sel'] == 3 and c['HOLD_CTRL'] == 1]
        allc = pick
    p = build(tag, allc, act_off)
    if tag.startswith('bounded'):
        p['corners'] = CORNERS_BOUNDED; p['corner_source'] = 'tx_first_hop_branches_001 bounded_after (diagnostic copy)'
        write_json(RESULT_ROOT / tag / 'src/PLAN.json', p)
    if tag.startswith('rebuild'):
        p['corners'] = CORNERS_REBUILD; p['corner_source'] = desc(rebuild)
        write_json(RESULT_ROOT / tag / 'src/PLAN.json', p)
    print(tag, len(p['cases']), 'cases', len(p['groups']), 'groups')

"""Coverage must reject missing/hidden data, changed drivers and invalid cuts."""
import unittest
from helix_isac.transport.tx_continuous_cdc_review import validate_coverage


def fixture():
    bounds=[];drivers=[];bits=[];cuts=[];stages=[];before=[];after=[]
    for name,width,sc,dc in [('commands',360,'ctrl_model','rf_model'),('response_lo',704,'rf_model','ctrl_model'),('response_hi',704,'rf_model','ctrl_model')]:
        bundle='mailbox/'+name;bounds.append(dict(bundle=bundle,actual_sources=str(width),destinations=str(width),budget_ns='4.069'))
        for i in range(width):
            source=f'{bundle}/src_hsdata_ff_reg[{i}]';dest=f'{bundle}/dest_hsdata_ff_reg[{i}]'
            drivers.append(dict(bundle=bundle,source=source,destination=dest,input_pin=dest+'/D',source_pin=source+'/C',type='FDRE',source_clock=sc,dest_clock=dc))
            bits.append(dict(bundle=bundle,source=source,destination=dest,startpoint=source+'/C',endpoint=dest+'/D',requirement_ns='4.069',slack_ns='3.5'))
            crossing=dict(source_clock=sc,dest_clock=dc,startpoint=source+'/C',endpoint=dest+'/D',requirement_ns='0.005',slack_ns='-.275')
            before.append(crossing);after.append(dict(crossing,requirement_ns='4.069',slack_ns='3.5'))
        for source,base,a,b in [(bundle+'/src_sendd_ff_reg',bundle+'/xpm_cdc_single_src2dest_inst/syncstages_ff_reg',sc,dc),(bundle+'/dest_req_ff_reg',bundle+'/xpm_cdc_single_dest2src_inst/syncstages_ff_reg',dc,sc)]:
            cuts.append(dict(source=source,destination=base+'[0]',source_clock=a,dest_clock=b,async_reg='1'))
            for i in range(1,3):stages.append(dict(source=f'{base}[{i-1}]',destination=f'{base}[{i}]',requirement_ns='4.069'if b=='rf_model'else'10',slack_ns='3.5'))
    for source,base,sc,dc in [('mailbox/command_fault_reg','mailbox/peer_sync_reg','ctrl_model','rf_model'),('rf_command_ready_reg','mailbox/ready_sync_reg','rf_model','ctrl_model')]:
        cuts.append(dict(source=source,destination=base+'[0]',source_clock=sc,dest_clock=dc,async_reg='1'))
        stages.append(dict(source=base+'[0]',destination=base+'[1]',requirement_ns='4.069'if dc=='rf_model'else'10',slack_ns='3.5'))
    for row in cuts:
        row.update(ignored_path_count='1',ignored_slack='')
        before.append(dict(source_clock=row['source_clock'],dest_clock=row['dest_clock'],startpoint=row['source']+'/C',endpoint=row['destination']+'/D',requirement_ns='0.005',slack_ns='-.275'))
    return bounds,drivers,bits,cuts,stages,before,after


class CoverageTests(unittest.TestCase):
    def test_all_raw_crossings_accounted_and_data_remains_timed(self):
        q=validate_coverage(*fixture());self.assertEqual((q['timed_data_bits'],q['first_stage_cuts'],q['timed_receiving_stage_paths']),(1768,8,14))
    def test_missing_bit_cannot_hide_behind_bus_summary(self):
        f=fixture();f[2].pop()
        with self.assertRaises(ValueError):validate_coverage(*f)
    def test_duplicate_destination_rejected(self):
        f=fixture();f[2][-1]=dict(f[2][0])
        with self.assertRaises(ValueError):validate_coverage(*f)
    def test_timed_source_must_match_actual_net_driver(self):
        f=fixture();f[2][0]['source']=f[2][1]['source']
        with self.assertRaises(ValueError):validate_coverage(*f)
    def test_large_fallback_delay_not_accepted(self):
        f=fixture();f[2][0]['requirement_ns']='1000'
        with self.assertRaises(ValueError):validate_coverage(*f)
    def test_negative_bit_slack_rejected(self):
        f=fixture();f[2][0]['slack_ns']='-.001'
        with self.assertRaises(ValueError):validate_coverage(*f)
    def test_cut_cannot_cover_second_receiving_stage(self):
        f=fixture();f[3][0]['destination']=f[3][0]['destination'].replace('[0]','[1]')
        with self.assertRaises(ValueError):validate_coverage(*f)
    def test_missing_async_reg_rejected(self):
        f=fixture();f[3][0]['async_reg']='0'
        with self.assertRaises(ValueError):validate_coverage(*f)
    def test_unaccounted_crossing_cannot_be_ignored(self):
        f=fixture();f[5].append(dict(f[5][0],endpoint='unreviewed/D'))
        with self.assertRaises(ValueError):validate_coverage(*f)
    def test_receiver_stage_timing_cannot_be_omitted(self):
        f=fixture();f[4].pop()
        with self.assertRaises(ValueError):validate_coverage(*f)
    def test_user_ignored_selector_witness_is_required(self):
        f=fixture();f[3][0]['ignored_path_count']='0'
        with self.assertRaises(ValueError):validate_coverage(*f)
    def test_ignored_path_cannot_have_a_finite_slack(self):
        f=fixture();f[3][0]['ignored_slack']='-.275'
        with self.assertRaises(ValueError):validate_coverage(*f)

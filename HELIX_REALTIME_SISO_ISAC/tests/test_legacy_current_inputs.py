"""Fail-closed guards for historical-to-current execution identity transitions."""
import copy
from pathlib import Path
import unittest
from unittest.mock import patch
import legacy_current_inputs as proof
from helix_isac.storage import checked,load


class LegacyCurrentInputGuardTests(unittest.TestCase):
    def row(self):
        m=load(checked(proof.QUALIFICATION))
        return next(r for r in m['cases'] if r['flow']=='control')

    def altered_receipt(self, mutate):
        row=self.row();target=Path(row['fresh_receipt']['path']);real=proof.load
        def read(path):
            data=real(path)
            if Path(path)==target:
                data=copy.deepcopy(data);mutate(data,row)
            return data
        with patch.object(proof,'load',side_effect=read):
            proof.verify_current_inputs(row['historical_receipt'],'control')

    def test_pass_label_cannot_replace_the_compiled_sm_input(self):
        def remove(data,row):
            target=row['fresh_current_inputs'][proof.CHANGED]
            data['compile_inputs']=[p for p in data['compile_inputs'] if p!=target]
        with self.assertRaisesRegex(ValueError,'fresh compile inputs differ|SM not compiled'):
            self.altered_receipt(remove)

    def test_pass_label_cannot_replace_a_successful_tool_wait(self):
        def fail(data,row):
            data['commands'][0]['returncode']=1
        with self.assertRaisesRegex(ValueError,'fresh command failed'):
            self.altered_receipt(fail)

    def test_old_result_cannot_use_an_unrelated_context_pass(self):
        row=self.row()
        with self.assertRaisesRegex(ValueError,'historical receipt identity changed'):
            proof.verify_current_inputs(row['historical_receipt'],'duplex')

    def test_a_new_unqualified_current_dut_edit_is_rejected(self):
        row=self.row();target=proof.PROJECT/proof.CHANGED;real=Path.read_bytes
        def altered(path):
            data=real(path)
            return data+b'\n' if path==target else data
        with patch.object(Path,'read_bytes',altered):
            with self.assertRaisesRegex(ValueError,'fresh compiled source differs'):
                proof.verify_current_inputs(row['historical_receipt'],'control')

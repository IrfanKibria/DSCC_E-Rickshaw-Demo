"""Offline tests do not require Django or MySQL. They check domain rule declarations."""
import json
import unittest
from pathlib import Path
from apps.core.workflow import RULES, FEES, get_rule, ALL_ACTIONS
from apps.core.catalog import PAGES, ROLE_SPECS, COMMON

ROOT=Path(__file__).resolve().parents[1]

class WorkflowTests(unittest.TestCase):
    def walk(self, kind, state, actions, target):
        for action in actions:
            rule=get_rule(kind,state,action)
            self.assertIsNotNone(rule,(kind,state,action))
            state=rule[0]
        self.assertEqual(state,target)

    def test_manufacturer(self):
        self.walk('manufacturer','submitted',['verify','technical','recommend','government','issue'],'issued')

    def test_chassis(self):
        self.walk('chassis','submitted',['approve','pay'],'allocated')
        self.walk('chassis','submitted',['return','resubmit','approve','pay'],'allocated')
        self.assertIsNone(get_rule('chassis','submitted','pay'))
        self.assertIsNone(get_rule('chassis','allocated','pay'))

    def test_license_full_path(self):
        self.walk('license','general_fee_due',['pay','apply_fitness','pay','schedule','pass','countersign','apply_license','approve','pay','authorize','print','qc_pass','dispatch','deliver'],'delivered')

    def test_reinspection_and_reprint(self):
        self.walk('license','scheduled',['fail','schedule','pass','return','schedule','pass','countersign'],'fitness_certified')
        self.walk('license','printed',['qc_fail','print','qc_pass','dispatch','failed_delivery','dispatch','deliver'],'delivered')

    def test_no_early_approval(self):
        for state,action in [('general_fee_due','apply_fitness'),('fitness_fee_due','schedule'),('scheduled','countersign'),('dmp_pending','apply_license'),('license_review','pay'),('license_fee_due','print'),('printed','dispatch'),('qc_passed','deliver'),('delivered','pay')]:
            self.assertIsNone(get_rule('license',state,action),(state,action))

    def test_fee_snapshot_stages(self):
        self.assertEqual(FEES,{'general_fee_due':'general','fitness_fee_due':'fitness','license_fee_due':'license','fee_due':'chassis'})
        for kind,states in RULES.items():
            for state,actions in states.items():
                if 'pay' in actions:
                    self.assertIn(state,FEES)
                    self.assertEqual(actions['pay'][1],'payment.own')

    def test_catalog_and_role_grants(self):
        data=json.loads((ROOT/'database/menu_catalog.json').read_text(encoding='utf-8'))
        self.assertEqual(len(data),195)
        self.assertEqual(sum(x['baseline'] for x in data),189)
        self.assertEqual(len({x['parent'] for x in data}),16)
        codes={x['code'] for x in data}
        self.assertEqual(len(codes),195)
        self.assertTrue(set(PAGES)<=codes)
        for name,(kind,actions,menus) in ROLE_SPECS.items():
            self.assertTrue(set(actions)<=set(ALL_ACTIONS),name)
            self.assertTrue(set(menus+COMMON)<=set(PAGES),name)
        self.assertNotIn('15.11',PAGES)  # No gateway configuration in this release.

if __name__=='__main__': unittest.main()

"""Pure workflow rules, independent of Django, for deterministic unit testing.

A state change is permitted only by an explicitly declared transition. Payment,
certificate and inventory side effects are performed atomically by services.py.
"""
RULES = {
    'manufacturer': {
        'submitted': {'verify': ('document_verified','manufacturer.verify'), 'reject': ('rejected','manufacturer.verify')},
        'document_verified': {'technical': ('technical_pass','manufacturer.technical'), 'reject': ('rejected','manufacturer.technical')},
        'technical_pass': {'recommend': ('recommended','manufacturer.recommend'), 'reject': ('rejected','manufacturer.recommend')},
        'recommended': {'government': ('government_approved','manufacturer.government'), 'reject': ('rejected','manufacturer.government')},
        'government_approved': {'issue': ('issued','manufacturer.issue')},
    },
    'chassis': {
        'submitted': {'approve': ('fee_due','chassis.approve'), 'return': ('returned','chassis.approve'), 'reject': ('rejected','chassis.approve')},
        'returned': {'resubmit': ('submitted','chassis.submit')},
        'fee_due': {'pay': ('allocated','payment.own')},
    },
    'license': {
        'general_fee_due': {'pay': ('general_paid','payment.own')},
        'general_paid': {'apply_fitness': ('fitness_fee_due','license.own')},
        'fitness_fee_due': {'pay': ('fitness_paid','payment.own')},
        'fitness_paid': {'schedule': ('scheduled','fitness.inspect')},
        'scheduled': {'pass': ('dmp_pending','fitness.inspect'), 'fail': ('reinspection','fitness.inspect')},
        'reinspection': {'schedule': ('scheduled','fitness.inspect')},
        'dmp_pending': {'countersign': ('fitness_certified','dmp.countersign'), 'return': ('reinspection','dmp.countersign')},
        'fitness_certified': {'apply_license': ('license_review','license.own')},
        'license_review': {'approve': ('license_fee_due','license.approve'), 'return': ('license_returned','license.approve'), 'reject': ('rejected','license.approve')},
        'license_returned': {'resubmit': ('license_review','license.own')},
        'license_fee_due': {'pay': ('plate_requested','payment.own')},
        'plate_requested': {'authorize': ('print_authorized','plate.authorize')},
        'print_authorized': {'print': ('printed','plate.print')},
        'printed': {'qc_pass': ('qc_passed','plate.qc'), 'qc_fail': ('print_authorized','plate.qc')},
        'qc_passed': {'dispatch': ('dispatched','plate.dispatch')},
        'dispatched': {'deliver': ('delivered','plate.dispatch'), 'failed_delivery': ('delivery_failed','plate.dispatch')},
        'delivery_failed': {'dispatch': ('dispatched','plate.dispatch')},
    },
}
FEES = {'general_fee_due':'general','fitness_fee_due':'fitness','license_fee_due':'license','fee_due':'chassis'}
LABELS = {'pay':'Simulate payment (UAT)','pass':'Pass inspection','fail':'Fail inspection','return':'Return for correction','government':'Government approval','issue':'Issue manufacturing approval','qc_pass':'Pass security QC','qc_fail':'Fail security QC','print':'Record physical printing','apply_license':'Submit formal license application','apply_fitness':'Submit fitness application','authorize':'Authorize print','deliver':'Confirm delivery','failed_delivery':'Record failed delivery'}
EXTRA_ACTIONS = {'chassis.submit','license.own','payment.own','production.manage','reconcile.prepare','reconcile.approve','fees.manage','branding.manage','reports.view'}
ALL_ACTIONS = sorted(EXTRA_ACTIONS | {p for states in RULES.values() for actions in states.values() for _,p in actions.values()})

def get_rule(kind, state, action):
    return RULES.get(kind, {}).get(state, {}).get(action)

def label(action):
    return LABELS.get(action, action.replace('_',' ').capitalize())

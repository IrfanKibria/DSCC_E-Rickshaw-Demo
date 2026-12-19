"""Map only implemented menu destinations. Reserved catalog rows remain visible in admin.

The original menu codes, Bengali labels and role matrix are retained in database/menu_catalog.json.
"""
# Code -> actual page; shared lists may be filtered by stage in views.py.
PAGES = {
    '1.1':'dashboard','1.2':'dashboard','1.3':'tasks',
    '2.1':'applications','2.3':'tasks','2.6':'applications',
    '3.2':'manufacturer','3.6':'manufacturer_verify','3.7':'manufacturer_technical',
    '3.9':'manufacturer_recommend','3.10':'manufacturer_government','3.11':'manufacturer_issue',
    '3.12':'manufacturer_issued','3.13':'users',
    '4.2':'new_chassis','4.3':'chassis','4.4':'chassis_approve','4.5':'chassis_registry',
    '4.6':'chassis_registry','4.7':'chassis_unused','4.11':'chassis','4.12':'chassis_fee',
    '5.1':'production','5.3':'produced','5.5':'production_qc','5.7':'inventory','5.8':'sales','5.9':'sold',
    '6.5':'registration','6.6':'license_review','6.12':'registration','6.13':'registration','6.14':'license_review',
    '7.1':'fitness','7.3':'fitness_schedule','7.4':'fitness_inspect','7.5':'fitness_results',
    '7.6':'reinspection','7.7':'dmp','7.8':'fitness_certified','7.10':'fitness',
    '10.1':'registration',
    '12.1':'invoices_due','12.7':'invoices','12.9':'reconciliation','12.11':'invoices',
    '13.9':'plates','13.13':'plates','13.14':'print_queue','13.15':'print_qc','13.16':'delivery',
    '14.1':'report_all','14.2':'report_manufacturer','14.3':'report_chassis',
    '14.4':'report_production','14.5':'report_sales','14.6':'report_license','14.7':'report_fitness','14.10':'report_revenue',
    '15.4':'fees','15.15':'branding',
    '16.1':'users','16.2':'users','16.4':'organizations','16.6':'roles','16.8':'menus','16.9':'roles','16.10':'roles','16.16':'audit','16.20':'profile','16.21':'password',
}
# Explicit starter permissions, not the original broad portal eligibility matrix.
COMMON = ['1.2','1.3','16.20','16.21']
ROLE_SPECS = {
 'Corporation Officer': ('corporation', ['manufacturer.verify','manufacturer.issue','chassis.approve','license.approve','reports.view'], ['2.1','2.3','3.2','3.6','3.11','3.12','4.3','4.4','4.6','4.11','4.12','6.5','6.6','6.14','7.8','14.1','14.2','14.3','14.6']),
 'Technical Reviewer': ('technical',['manufacturer.technical'],['3.7']),
 'Committee Member': ('committee',['manufacturer.recommend'],['3.9']),
 'Government Officer': ('government',['manufacturer.government'],['3.10']),
 'Factory Operator': ('factory',['chassis.submit','payment.own','production.manage','reports.view'],['4.2','4.3','4.5','4.7','4.11','4.12','5.1','5.3','5.5','5.7','5.8','5.9','12.1','12.7','14.3','14.4','14.5']),
 'Fitness Inspector': ('fitness',['fitness.inspect','reports.view'],['7.1','7.3','7.4','7.5','7.6','7.8','7.10','14.7']),
 'DMP Officer': ('dmp',['dmp.countersign'],['7.7','7.8','10.1']),
 'Revenue Officer': ('revenue',['reports.view'],['12.1','12.7','12.11','14.10']),
 'Accounts Preparer': ('accounts',['reconcile.prepare'],['12.9']),
 'Accounts Approver': ('accounts',['reconcile.approve'],['12.9']),
 'Print Operator': ('print',['plate.authorize','plate.print'],['13.9','13.14']),
 'Quality Controller': ('qc',['plate.qc'],['13.15']),
 'Dispatch Officer': ('dispatch',['plate.dispatch'],['13.16']),
 'Citizen': ('citizen',['license.own','payment.own'],[]),
}

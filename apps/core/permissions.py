"""Portal, action, menu and record access are checked independently of UI visibility."""
from .models import Application, Chassis, Menu
from .catalog import ROLE_SPECS
from .workflow import RULES

ROLE_KINDS = {
    'corporation': ['manufacturer','chassis','license'],
    'technical':['manufacturer'],'committee':['manufacturer'],'government':['manufacturer'],
    'fitness':['license'],'dmp':['license'],'revenue':['manufacturer','chassis','license'],
    'accounts':['manufacturer','chassis','license'],'print':['license'],'qc':['license'],'dispatch':['license'],
}

def is_master(user):
    return user.is_authenticated and user.is_active and user.portal == 'master' and (user.is_superuser or (user.role_id and user.organization_id and user.organization.active and user.role.kind == user.organization.kind and user.role.kind != 'citizen'))

def is_citizen(user):
    return user.is_authenticated and user.is_active and user.portal == 'citizen' and not user.is_superuser

ACTION_MENUS = {
    'manufacturer.verify': {'3.6'}, 'manufacturer.technical': {'3.7'},
    'manufacturer.recommend': {'3.9'}, 'manufacturer.government': {'3.10'},
    'manufacturer.issue': {'3.11'}, 'chassis.submit': {'4.2'},
    'chassis.approve': {'4.4'}, 'payment.own': {'4.12','12.1'},
    'production.manage': {'5.1','5.5','5.8'}, 'fitness.inspect': {'7.3','7.4','7.6'},
    'dmp.countersign': {'7.7'}, 'license.approve': {'6.6','6.14'},
    'plate.authorize': {'13.14'}, 'plate.print': {'13.14'}, 'plate.qc': {'13.15'},
    'plate.dispatch': {'13.16'}, 'reconcile.prepare': {'12.9'}, 'reconcile.approve': {'12.9'},
    'reports.view': {'14.1','14.2','14.3','14.4','14.5','14.6','14.7','14.10'},
    'fees.manage': {'15.4'}, 'branding.manage': {'15.15'},
}
# An administrator may revoke grants, but cannot grant incompatible institutional powers.
KIND_ACTIONS = {}
for kind, actions, _ in ROLE_SPECS.values():
    KIND_ACTIONS.setdefault(kind,set()).update(actions)


def active_menu_codes(user):
    if not is_master(user):
        return set()
    if user.is_superuser:
        return set(Menu.objects.filter(active=True).exclude(page='').values_list('code',flat=True))
    if not hasattr(user,'_dscc_menu_codes'):
        user._dscc_menu_codes = set(Menu.objects.filter(active=True,code__in=user.role.menus).exclude(page='').values_list('code',flat=True))
    return user._dscc_menu_codes


def can(user, action):
    if not user.is_authenticated or not user.is_active:
        return False
    if is_citizen(user):
        return action in {'license.own','payment.own'}
    if not is_master(user):
        return False
    # Superuser is an administrator; payment must still be made by the applicant.
    if user.is_superuser:
        return action not in {'payment.own','license.own','chassis.submit','production.manage'}
    return bool(action in user.role.actions and action in KIND_ACTIONS.get(user.role.kind,set()) and ACTION_MENUS.get(action,set()) & active_menu_codes(user))

def menu_allowed(user, menu):
    return bool(is_master(user) and menu.active and menu.page and (user.is_superuser or menu.code in user.role.menus))

def application_scope(user):
    qs = Application.objects.all()
    if is_citizen(user):
        return qs.filter(kind='license', owner=user)
    if not is_master(user):
        return qs.none()
    if user.is_superuser:
        return qs
    codes = active_menu_codes(user)
    kinds = set()
    if codes & {'2.1','2.3','2.6','14.1','12.1','12.7','12.9','12.11','14.10'}:
        kinds.update({'manufacturer','chassis','license'})
    if any(code.startswith('3.') for code in codes) or '14.2' in codes: kinds.add('manufacturer')
    if any(code.startswith(('4.','5.')) for code in codes) or codes & {'14.3','14.4','14.5'}: kinds.add('chassis')
    if any(code.startswith(('6.','7.','10.','13.')) for code in codes) or codes & {'14.6','14.7'}: kinds.add('license')
    if user.role.kind == 'factory':
        return qs.filter(kind='chassis', organization=user.organization) if 'chassis' in kinds else qs.none()
    # UAT single-jurisdiction roles; production assignment/zone scopes pending.
    return qs.filter(kind__in=kinds & set(ROLE_KINDS.get(user.role.kind, [])))

def chassis_scope(user):
    qs = Chassis.objects.all()
    if is_citizen(user):
        return qs.filter(buyer=user)
    if is_master(user):
        if user.is_superuser: return qs
        if not any(c.startswith(('4.','5.')) or c in {'14.3','14.4','14.5'} for c in active_menu_codes(user)):
            return qs.none()
        if user.role.kind == 'corporation': return qs
        if user.role.kind == 'factory':
            return qs.filter(organization=user.organization)
    return qs.none()

def can_act(user, application, action, permission):
    if not can(user, permission):
        return False
    if action == 'pay':
        return (is_citizen(user) and application.owner_id == user.id and application.kind == 'license') or (is_master(user) and not user.is_superuser and user.role.kind == 'factory' and application.kind == 'chassis' and application.organization_id == user.organization_id)
    if permission == 'license.own':
        return is_citizen(user) and application.owner_id == user.id
    if permission == 'chassis.submit':
        return is_master(user) and not user.is_superuser and user.role.kind == 'factory' and application.organization_id == user.organization_id
    return is_master(user)

def available_actions(user, application):
    return [action for action, (_, permission) in RULES.get(application.kind, {}).get(application.state, {}).items() if can_act(user, application, action, permission)]

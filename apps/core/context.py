"""Shared header and sidebar data from the central database."""
from .models import Branding, Menu
from .permissions import is_master, is_citizen, menu_allowed

def portal_context(request):
    brand = Branding.objects.filter(pk=1).first()
    # No database-backed route links are trusted: URL patterns are fixed in code.
    bn = request.session.get('language') == 'bn'
    master = is_master(request.user)
    groups = {}
    if master:
        for menu in Menu.objects.all():
            if menu_allowed(request.user,menu):
                groups.setdefault(menu.parent, {'name':menu.main_bn if bn else menu.main_en,'items':[]})['items'].append({'code':menu.code,'name':menu.bn if bn else menu.en})
    return {'brand':brand,'brand_name': (brand.name_bn if bn else brand.name_en) if brand else 'Dhaka South City Corporation', 'theme':brand.theme if brand else 'forest','nav_groups':list(groups.values()),'master_session':master,'citizen_session':is_citizen(request.user),'bn':bn}

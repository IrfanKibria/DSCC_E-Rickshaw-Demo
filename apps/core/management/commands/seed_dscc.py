"""Idempotent seed command: preserve existing administrator edits on repeated runs."""
import json
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.core.models import Branding, FeeRate, Menu, Organization, Role
from apps.core.catalog import PAGES, ROLE_SPECS, COMMON

class Command(BaseCommand):
    help = 'Initialize menu catalog, starter roles and fictional UAT fee rates.'
    @transaction.atomic
    def handle(self,*args,**options):
        catalog = json.loads((settings.BASE_DIR/'database/menu_catalog.json').read_text(encoding='utf-8'))
        for row in catalog:
            code = row['code']
            defaults = {k:row[k] for k in ('parent','main_en','main_bn','en','bn','baseline','source_roles')}
            defaults.update(page=PAGES.get(code,''),position=int(code.split('.')[1]))
            Menu.objects.get_or_create(code=code,defaults=defaults)
        for name,(kind,actions,menus) in ROLE_SPECS.items():
            Role.objects.get_or_create(name=name,defaults={'kind':kind,'actions':actions,'menus':list(dict.fromkeys(COMMON+menus)) if kind!='citizen' else []})
            if kind not in {'factory','citizen'}:
                Organization.objects.get_or_create(name='UAT '+kind.title(),defaults={'kind':kind})
        for code,amount in {'general':100,'fitness':200,'license':500,'chassis':100}.items():
            FeeRate.objects.get_or_create(code=code,defaults={'amount':amount})
        Branding.objects.get_or_create(pk=1)
        self.stdout.write(self.style.SUCCESS(f'Initialized {len(catalog)} catalog entries and {len(ROLE_SPECS)} role templates. Fee amounts are fictional UAT values.'))

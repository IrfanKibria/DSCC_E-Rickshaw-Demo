"""Optional fictional accounts; passwords are entered locally, never bundled."""
import getpass
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from apps.core.models import User, Role, Organization

class Command(BaseCommand):
    help = 'Create optional fictional local testing accounts with your own shared UAT password.'
    @transaction.atomic
    def handle(self,*args,**kwargs):
        password = getpass.getpass('Choose a test-only password (12+ characters): ')
        try:
            validate_password(password)
        except ValidationError as exc:
            raise CommandError('; '.join(exc.messages))
        for role in Role.objects.exclude(kind='factory').order_by('id'):
            username = role.name.lower().replace(' ','_')+'_demo'
            if User.objects.filter(username=username).exists():
                self.stdout.write(f'Skipped existing {username}')
                continue
            citizen = role.kind=='citizen'
            org = None if citizen else Organization.objects.get(name='UAT '+role.kind.title())
            User.objects.create_user(username=username,password=password,first_name='UAT '+role.name,portal='citizen' if citizen else 'master',role=role,organization=org)
            self.stdout.write(username)

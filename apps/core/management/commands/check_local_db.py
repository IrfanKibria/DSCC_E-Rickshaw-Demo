"""Non-destructive preflight check before creating any schema."""
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = 'Check the local Django database connection, version and existing tables.'

    def handle(self, *args, **options):
        if connection.settings_dict['HOST'] not in {'localhost', '127.0.0.1', '::1'}:
            raise CommandError('This release is local only. Use a local database.')
        if connection.settings_dict['NAME'] != 'dscc_erickshaw_django':
            raise CommandError('Use the dedicated dscc_erickshaw_django database for this release.')
        with connection.cursor() as cursor:
            cursor.execute('SELECT DATABASE(), VERSION(), @@default_storage_engine')
            name, version, engine = cursor.fetchone()
            self.stdout.write(f'Database: {name}\nVersion: {version}\nEngine: {engine}')
            if str(engine).lower() != 'innodb':
                raise CommandError('Use the InnoDB storage engine.')
            tables = set(connection.introspection.table_names(cursor))
            if tables and not {'django_migrations', 'core_user'}.issubset(tables):
                raise CommandError('Database contains unrelated or incomplete tables. Stop and inspect; do not migrate over them.')
        self.stdout.write(self.style.SUCCESS(f'Connection verified. Existing tables: {len(tables)}.'))

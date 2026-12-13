"""
Management command to activate all inactive users in the database.
Run with: python manage.py activate_users
"""
from django.core.management.base import BaseCommand
from accounts.models import Account


class Command(BaseCommand):
    help = 'Activate all inactive users in the database'

    def handle(self, *args, **options):
        # Get all inactive users
        inactive_users = Account.objects.filter(is_active=False)
        count = inactive_users.count()

        if count == 0:
            self.stdout.write(self.style.SUCCESS('No inactive users found.'))
            return

        # Activate all inactive users
        inactive_users.update(is_active=True)

        self.stdout.write(
            self.style.SUCCESS(f'Successfully activated {count} user(s).')
        )

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand

from accounts.roles import MANAGER, PURCHASING, WAREHOUSE

PASSWORD = 'Demo.2026'

# username -> roles
SAMPLE_USERS = {
    'warehouse1': [WAREHOUSE],
    'purchasing1': [PURCHASING],
    'manager1': [MANAGER],
    'multirole1': [WAREHOUSE, PURCHASING],
}


class Command(BaseCommand):
    help = 'Create the sample users for the demo. Safe to run more than once.'

    def handle(self, *args, **options):
        for username, roles in SAMPLE_USERS.items():
            user, created = User.objects.get_or_create(username=username)
            user.set_password(PASSWORD)
            user.save()
            user.groups.set(Group.objects.filter(name__in=roles))

            action = 'Created' if created else 'Updated'
            self.stdout.write(f'{action} {username} ({", ".join(roles)})')

        self.stdout.write(self.style.SUCCESS(f'All sample users have the password: {PASSWORD}'))

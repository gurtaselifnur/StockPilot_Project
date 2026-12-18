from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase

from accounts.management.commands.seed_users import PASSWORD
from accounts.roles import MANAGER, PURCHASING, WAREHOUSE, has_role


class SeedUsersTests(TestCase):
    def run_command(self):
        call_command('seed_users', stdout=StringIO())

    def test_creates_users_with_their_roles(self):
        """TC-ARZ-09 -> FR-02: the demo users are created with their roles."""
        self.run_command()

        manager = User.objects.get(username='manager1')
        self.assertTrue(manager.check_password(PASSWORD))
        self.assertTrue(has_role(manager, MANAGER))

        warehouse = User.objects.get(username='warehouse1')
        self.assertTrue(has_role(warehouse, WAREHOUSE))
        self.assertFalse(has_role(warehouse, PURCHASING))

        multirole = User.objects.get(username='multirole1')
        self.assertTrue(has_role(multirole, WAREHOUSE))
        self.assertTrue(has_role(multirole, PURCHASING))

    def test_running_twice_does_not_create_duplicates(self):
        """TC-ARZ-10: running the command twice does not create duplicate users."""
        self.run_command()
        self.run_command()

        self.assertEqual(User.objects.count(), 4)

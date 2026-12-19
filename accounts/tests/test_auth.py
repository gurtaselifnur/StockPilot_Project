from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from accounts.roles import MANAGER, PURCHASING, WAREHOUSE, has_role

PASSWORD = 'Stok.2026a'


def make_user(username, *roles):
    user = User.objects.create_user(username, password=PASSWORD)
    for role in roles:
        user.groups.add(Group.objects.get(name=role))
    return user


class PasswordTests(TestCase):
    """TC-ARZ-01 (Unit): the password is stored as a hash."""

    def test_password_is_hashed_and_matches(self):
        user = make_user('depo1', WAREHOUSE)
        self.assertNotEqual(user.password, PASSWORD)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.check_password('wrong-password'))


class RoleTests(TestCase):
    """TC-ARZ-05 (Unit): a user with more than one role."""

    def test_user_with_two_roles_has_both(self):
        user = make_user('multirole', WAREHOUSE, PURCHASING)
        self.assertTrue(has_role(user, WAREHOUSE))
        self.assertTrue(has_role(user, PURCHASING))
        self.assertFalse(has_role(user, MANAGER))

    def test_manager_has_every_role(self):
        """TC-ARZ-15 -> FR-02: a Manager has access to every role."""
        user = make_user('yonetici1', MANAGER)
        self.assertTrue(has_role(user, WAREHOUSE))
        self.assertTrue(has_role(user, PURCHASING))


class LoginTests(TestCase):
    """Login and redirects (Integration)."""

    def test_anonymous_user_is_redirected_to_login(self):
        """TC-ARZ-11 -> FR-01: an anonymous user is sent to the login page."""
        response = self.client.get(reverse('home'))
        self.assertRedirects(response, reverse('accounts:login') + '?next=/')

    def test_wrong_password_is_rejected(self):
        """TC-ARZ-03"""
        make_user('depo1', WAREHOUSE)
        response = self.client.post(reverse('accounts:login'), {
            'username': 'depo1',
            'password': 'wrong-password',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid username or password.')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_correct_password_logs_in(self):
        """TC-ARZ-12 -> FR-01: the correct password logs the user in."""
        make_user('depo1', WAREHOUSE)
        response = self.client.post(reverse('accounts:login'), {
            'username': 'depo1',
            'password': PASSWORD,
        })
        self.assertRedirects(response, reverse('home'))

    def test_logout_with_get_is_not_allowed(self):
        """TC-ARZ-13 -> FR-01: logout with GET is not allowed (405)."""
        user = make_user('depo1', WAREHOUSE)
        self.client.force_login(user)
        response = self.client.get(reverse('accounts:logout'))
        self.assertEqual(response.status_code, 405)


class PermissionTests(TestCase):
    """Role-based authorization (Integration)."""

    def test_warehouse_staff_cannot_open_audit_log(self):
        """TC-ARZ-04"""
        self.client.force_login(make_user('depo1', WAREHOUSE))
        response = self.client.get(reverse('accounts:audit_log_list'))
        self.assertEqual(response.status_code, 403)

    def test_manager_can_open_audit_log(self):
        """TC-ARZ-14 -> FR-03: the Manager can open the audit log."""
        self.client.force_login(make_user('yonetici1', MANAGER))
        response = self.client.get(reverse('accounts:audit_log_list'))
        self.assertEqual(response.status_code, 200)

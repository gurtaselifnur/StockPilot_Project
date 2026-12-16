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
    """TC-ARZ-01 (Unit): şifre hash'lenerek saklanır."""

    def test_sifre_duz_metin_saklanmaz_ve_dogru_eslesir(self):
        user = make_user('depo1', WAREHOUSE)
        self.assertNotEqual(user.password, PASSWORD)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.check_password('yanlis-sifre'))


class RoleTests(TestCase):
    """TC-ARZ-05 (Unit): birden fazla rolü olan kullanıcı."""

    def test_iki_rolu_olan_kullanici_iki_role_de_sahip(self):
        user = make_user('cokrollu', WAREHOUSE, PURCHASING)
        self.assertTrue(has_role(user, WAREHOUSE))
        self.assertTrue(has_role(user, PURCHASING))
        self.assertFalse(has_role(user, MANAGER))

    def test_yonetici_her_role_erisir(self):
        user = make_user('yonetici1', MANAGER)
        self.assertTrue(has_role(user, WAREHOUSE))
        self.assertTrue(has_role(user, PURCHASING))


class LoginTests(TestCase):
    """Giriş ve yönlendirme (Integration)."""

    def test_giris_yapmayan_giris_sayfasina_yonlendirilir(self):
        response = self.client.get(reverse('home'))
        self.assertRedirects(response, reverse('accounts:login') + '?next=/')

    def test_yanlis_sifre_reddedilir(self):
        """TC-ARZ-03"""
        make_user('depo1', WAREHOUSE)
        response = self.client.post(reverse('accounts:login'), {
            'username': 'depo1',
            'password': 'yanlis-sifre',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Kullanıcı adı veya şifre hatalı.')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_dogru_sifreyle_giris_yapilir(self):
        make_user('depo1', WAREHOUSE)
        response = self.client.post(reverse('accounts:login'), {
            'username': 'depo1',
            'password': PASSWORD,
        })
        self.assertRedirects(response, reverse('home'))

    def test_cikis_get_ile_yapilamaz(self):
        user = make_user('depo1', WAREHOUSE)
        self.client.force_login(user)
        response = self.client.get(reverse('accounts:logout'))
        self.assertEqual(response.status_code, 405)


class PermissionTests(TestCase):
    """Rol bazlı yetki (Integration)."""

    def test_depo_personeli_denetim_kaydina_erisemez(self):
        """TC-ARZ-04"""
        self.client.force_login(make_user('depo1', WAREHOUSE))
        response = self.client.get(reverse('accounts:audit_log_list'))
        self.assertEqual(response.status_code, 403)

    def test_yonetici_denetim_kaydina_erisir(self):
        self.client.force_login(make_user('yonetici1', MANAGER))
        response = self.client.get(reverse('accounts:audit_log_list'))
        self.assertEqual(response.status_code, 200)

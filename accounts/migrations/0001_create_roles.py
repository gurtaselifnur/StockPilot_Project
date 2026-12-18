from django.db import migrations

# The original Turkish role names. They are renamed to English in 0002.
# Migrations must not change once applied, so the names are written here, not imported.
ROLES = ['Depo Personeli', 'Satın Alma Sorumlusu', 'Yönetici']


def create_roles(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    for name in ROLES:
        Group.objects.get_or_create(name=name)


def delete_roles(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    Group.objects.filter(name__in=ROLES).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunPython(create_roles, delete_roles),
    ]

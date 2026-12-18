from django.db import migrations

# Old name -> new name. Users keep their roles because only the group name changes.
RENAMES = {
    'Depo Personeli': 'Warehouse Staff',
    'Satın Alma Sorumlusu': 'Purchasing Officer',
    'Yönetici': 'Manager',
}


def rename_to_english(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    for old, new in RENAMES.items():
        Group.objects.filter(name=old).update(name=new)


def rename_to_turkish(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    for old, new in RENAMES.items():
        Group.objects.filter(name=new).update(name=old)


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0001_create_roles'),
    ]

    operations = [
        migrations.RunPython(rename_to_english, rename_to_turkish),
    ]

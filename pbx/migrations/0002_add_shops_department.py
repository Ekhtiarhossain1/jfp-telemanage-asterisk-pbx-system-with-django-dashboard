from django.db import migrations


def add_shops_department(apps, schema_editor):
    Department = apps.get_model("pbx", "Department")
    Department.objects.get_or_create(
        name="Shops",
        defaults={"extension_prefix": "2000s"},
    )


class Migration(migrations.Migration):
    dependencies = [
        ("pbx", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(add_shops_department, migrations.RunPython.noop),
    ]

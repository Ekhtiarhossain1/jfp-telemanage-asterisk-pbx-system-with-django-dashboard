from django.db import migrations, models


def set_security_ivr_option(apps, schema_editor):
    Department = apps.get_model("pbx", "Department")
    Department.objects.filter(name__iexact="Security").update(ivr_option="1")


class Migration(migrations.Migration):
    dependencies = [
        ("pbx", "0004_department_queue_extension"),
    ]

    operations = [
        migrations.AddField(
            model_name="department",
            name="ivr_option",
            field=models.CharField(blank=True, max_length=1, null=True, unique=True),
        ),
        migrations.RunPython(set_security_ivr_option, migrations.RunPython.noop),
    ]

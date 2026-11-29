from django.db import migrations, models


def set_default_queue_extensions(apps, schema_editor):
    Department = apps.get_model("pbx", "Department")
    for department in Department.objects.all():
        prefix = (department.extension_prefix or "").strip().lower()
        if len(prefix) == 5 and prefix[:4].isdigit() and prefix.endswith("s"):
            department.queue_extension = prefix[:4]
            department.save(update_fields=["queue_extension"])


class Migration(migrations.Migration):
    dependencies = [
        ("pbx", "0003_clientprofile"),
    ]

    operations = [
        migrations.AddField(
            model_name="department",
            name="queue_extension",
            field=models.CharField(blank=True, max_length=4, null=True, unique=True),
        ),
        migrations.RunPython(set_default_queue_extensions, migrations.RunPython.noop),
    ]

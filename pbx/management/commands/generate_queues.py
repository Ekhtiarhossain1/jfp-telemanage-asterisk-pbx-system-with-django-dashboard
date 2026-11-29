import re
import subprocess

from django.core.management.base import BaseCommand

from pbx.models import Department


OUTPUT_PATH = "/etc/asterisk/jfp_queues.conf"


def queue_name(department_name):
    """Return the stable Asterisk queue name for a department."""
    slug = re.sub(r"[^a-z0-9]+", "-", department_name.lower()).strip("-")
    return f"jfp-{slug}" if slug else "jfp-department"


def build_queue_config():
    """Build every department queue from active, assigned extensions."""
    lines = [
        "; Queue membership comes from each extension's Department field.",
        "",
    ]

    departments = Department.objects.order_by("name").prefetch_related("extension_set")
    for department in departments:
        lines.extend([
            f"[{queue_name(department.name)}]",
            "musicclass = default",
            "strategy = ringall",
            "timeout = 20",
            "retry = 3",
            "maxlen = 0",
            "joinempty = no",
            "leavewhenempty = yes",
        ])
        extensions = department.extension_set.filter(is_active=True).order_by("extension_number")
        for extension in extensions:
            display_name = extension.display_name.replace("\n", " ").replace("\r", " ")
            lines.append(
                f"member => PJSIP/{extension.extension_number},0,{display_name}"
            )
        lines.append("")

    return "\n".join(lines)


class Command(BaseCommand):
    help = "Regenerate department call queues and reload Asterisk queues"

    def add_arguments(self, parser):
        parser.add_argument(
            "--stdout",
            action="store_true",
            help="Print the generated configuration without writing or reloading.",
        )

    def handle(self, *args, **options):
        content = build_queue_config()
        if options["stdout"]:
            self.stdout.write(content)
            return

        try:
            subprocess.run(
                ["sudo", "tee", OUTPUT_PATH],
                input=content.encode(),
                check=True,
                stdout=subprocess.DEVNULL,
            )
        except subprocess.CalledProcessError as error:
            self.stderr.write(self.style.ERROR(f"Failed to write queue config: {error}"))
            return

        try:
            subprocess.run(
                ["sudo", "asterisk", "-rx", "queue reload all"], check=True
            )
        except subprocess.CalledProcessError as error:
            self.stderr.write(self.style.ERROR(f"Failed to reload queues: {error}"))
            return

        queue_count = Department.objects.count()
        self.stdout.write(self.style.SUCCESS(f"Wrote {queue_count} queue(s) and reloaded Asterisk queues."))

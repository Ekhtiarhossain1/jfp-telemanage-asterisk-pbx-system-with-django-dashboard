import subprocess

from django.core.management.base import BaseCommand

from pbx.management.commands.generate_queues import queue_name
from pbx.models import Department


OUTPUT_PATH = "/etc/asterisk/jfp_department_routes.conf"


def build_department_routes():
    """Build direct, editable queue entry routes for each configured department."""
    lines = [
        "; Each route sends a department access number to its generated queue.",
        "",
        "[internal]",
    ]
    departments = Department.objects.exclude(queue_extension__isnull=True).exclude(
        queue_extension=""
    ).order_by("queue_extension")
    for department in departments:
        number = department.queue_extension
        lines.extend([
            f"; {department.name} department queue access.",
            f"exten => {number},1,Answer()",
            " same => n,Set(TIMEOUT(absolute)=30)",
            f" same => n,Queue({queue_name(department.name)})",
            " same => n,Hangup()",
            "",
        ])
    return "\n".join(lines)


class Command(BaseCommand):
    help = "Generate department queue dialplan routes and reload the dialplan"

    def add_arguments(self, parser):
        parser.add_argument(
            "--print-routes",
            dest="print_routes",
            action="store_true",
            help="Print the generated dialplan without writing or reloading.",
        )

    def handle(self, *args, **options):
        content = build_department_routes()
        if options["print_routes"]:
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
            self.stderr.write(self.style.ERROR(f"Failed to write dialplan routes: {error}"))
            return

        try:
            subprocess.run(
                ["sudo", "asterisk", "-rx", "dialplan reload"], check=True
            )
        except subprocess.CalledProcessError as error:
            self.stderr.write(self.style.ERROR(f"Failed to reload dialplan: {error}"))
            return

        self.stdout.write(self.style.SUCCESS("Wrote department queue routes and reloaded dialplan."))

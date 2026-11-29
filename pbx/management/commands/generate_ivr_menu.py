import subprocess

from django.core.management.base import BaseCommand

from pbx.management.commands.generate_queues import queue_name
from pbx.models import Department


OUTPUT_PATH = "/etc/asterisk/jfp_ivr_menu.conf"


def build_ivr_menu():
    """Build IVR digit routes from staff-managed department mappings."""
    lines = [
        "; It is included inside the [jfp-ivr] context.",
        "",
    ]
    departments = Department.objects.exclude(ivr_option__isnull=True).exclude(
        ivr_option=""
    ).order_by("ivr_option")
    for department in departments:
        lines.extend([
            f"; Press {department.ivr_option} for {department.name}.",
            f"exten => {department.ivr_option},1,Set(TIMEOUT(absolute)=30)",
            f" same => n,Queue({queue_name(department.name)})",
            " same => n,Hangup()",
            "",
        ])
    return "\n".join(lines)


class Command(BaseCommand):
    help = "Generate IVR department menu routes and reload the dialplan"

    def add_arguments(self, parser):
        parser.add_argument("--print-routes", dest="print_routes", action="store_true")

    def handle(self, *args, **options):
        content = build_ivr_menu()
        if options["print_routes"]:
            self.stdout.write(content)
            return
        try:
            subprocess.run(["sudo", "tee", OUTPUT_PATH], input=content.encode(), check=True, stdout=subprocess.DEVNULL)
            subprocess.run(["sudo", "asterisk", "-rx", "dialplan reload"], check=True)
        except subprocess.CalledProcessError as error:
            self.stderr.write(self.style.ERROR(f"Failed to generate IVR menu: {error}"))
            return
        self.stdout.write(self.style.SUCCESS("Wrote IVR menu routes and reloaded dialplan."))

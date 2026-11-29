import subprocess
from django.core.management.base import BaseCommand
from pbx.models import Extension

OUTPUT_PATH = "/etc/asterisk/pjsip_extensions.conf"


class Command(BaseCommand):
    help = "Regenerate pjsip_extensions.conf from the Extension table and reload PJSIP"

    def handle(self, *args, **options):
        extensions = Extension.objects.filter(is_active=True)

        lines = []
        for ext in extensions:
            num = ext.extension_number
            pwd = ext.sip_password
            lines.append(f"[{num}]")
            lines.append("type=endpoint")
            lines.append("context=internal")
            lines.append("disallow=all")
            lines.append("allow=ulaw,alaw,g722,opus")
            lines.append("dtmf_mode=rfc4733")
            lines.append(f"auth={num}")
            lines.append(f"aors={num}")
            lines.append("force_rport=yes")
            lines.append("rewrite_contact=yes")
            lines.append("rtp_symmetric=yes")
            lines.append("")
            lines.append(f"[{num}]")
            lines.append("type=auth")
            lines.append("auth_type=userpass")
            lines.append(f"password={pwd}")
            lines.append(f"username={num}")
            lines.append("")
            lines.append(f"[{num}]")
            lines.append("type=aor")
            lines.append("max_contacts=1")
            lines.append("remove_existing=yes")
            lines.append("")

        content = "\n".join(lines)

        try:
            subprocess.run(
                ["sudo", "tee", OUTPUT_PATH],
                input=content.encode(),
                check=True,
                stdout=subprocess.DEVNULL,
            )
        except subprocess.CalledProcessError as e:
            self.stderr.write(self.style.ERROR(f"Failed to write config: {e}"))
            return

        try:
            subprocess.run(["sudo", "asterisk", "-rx", "pjsip reload"], check=True)
        except subprocess.CalledProcessError as e:
            self.stderr.write(self.style.ERROR(f"Failed to reload pjsip: {e}"))
            return

        self.stdout.write(self.style.SUCCESS(f"Wrote {len(extensions)} extension(s) and reloaded PJSIP."))

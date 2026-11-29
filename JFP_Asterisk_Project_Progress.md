# JFP TeleManage

**Purpose of this document:** Give any AI assistant (or future me) everything needed to continue this project without re-deriving what's already been solved. This covers the full project vision, current build status, exact working configs, and every bug already fixed — so time isn't wasted re-debugging solved problems.

**Last updated:** 2026-09-23. Phases 1–3 are complete. Department-based extension allocation, dashboard-synchronised department queues, staff/client login, and the future-SIP-trunk dialplan are working. JFP TeleManage has a custom Django dashboard, detailed extension and department views, a client portal, CDR call history, system status, an IVR on `7000`, and generated queues. A Callcentric PJSIP trunk was configured locally and loaded by Asterisk, but its registration is currently rejected with SIP `403`; real external calling therefore remains unverified pending provider/IP-whitelist troubleshooting.

---

## 1. Project Context

**Who:** Ekhtiar, CSE student at IUBAT (Dhaka), doing a networking internship practicum. Focus area: networking/cybersecurity. Learning style: incremental, hands-on, step-by-step — not copy-pasting whole solutions, wants to understand each piece.

**The assignment:** Supervisor specified the practicum project must use **Asterisk**, themed around **Jamuna Future Park (JFP)** — a real shopping mall in Dhaka — and must be a "complete, large solution," not a toy two-phone demo.

---

## 2. ⚠️ ARCHITECTURE CHANGE — Read This First

The project **moved off the original VirtualBox VM setup**. The machine is now **dual-booted directly with Ubuntu** (native install, not a VM). This was a deliberate simplification — one less layer, and it eliminated an entire class of bugs the VM setup kept causing (the stale VirtualBox Host-Only Adapter address, 192.168.56.1, repeatedly leaking into SIP/RTP traffic).

**Current physical setup:**
- Same laptop, dual-booted: Windows and native Ubuntu (25.10 "resolute" release, judging from apt output) as two separate bootable OSes — only one runs at a time.
- Asterisk, MySQL, and Django all run **directly on native Ubuntu** — no VM.
- Because Windows and Ubuntu can't run simultaneously, MicroSIP (Windows-only) is no longer usable. **Extension 1001 now uses "Smart SIP Phone"**, a Linux SIP client running natively on the same Ubuntu machine.
- **Extension 1002 is unchanged**: Zoiper on Android, connecting over WiFi.
- The machine's single real network IP is now used everywhere (no more separate "VM IP" vs "Windows host IP" — that whole distinction is gone). Confirm current IP with `ip a` if unsure.
- VLAN/QoS network design is still being done separately in Cisco Packet Tracer as documentation only — not connected to the live Asterisk system.

**The native-Ubuntu rebuild of core Asterisk is COMPLETE and confirmed working** (registration + bidirectional calling + audio both ways), with every fix from the VM era folded in from the start (see Section 6).

---

## 3. Full Project Vision (agreed scope)

### Core telephony (Asterisk) — planned features
- Department-based extensions (Security, Info Desk, Management, IT, Parking, Maintenance, Reception)
- IVR (auto-attendant) routing callers by department
- Call queues (multiple agents per department)
- Voicemail per extension
- Call recording for select departments
- Emergency broadcast extension (one number rings multiple security extensions at once)
- Conference bridge
- CDR (Call Detail Records) — Asterisk logs this natively

### Management website (web layer) — planned pages
- Dashboard/home (live-ish stats: calls today, missed calls, extensions online)
- **Extensions management — Ekhtiar wants to actually add/edit/manage extensions from the website, not just view them.**
- Departments management
- Call history (CDR) — searchable/filterable
- Recordings list with playback
- Queue status
- Emergency log
- System status

### Explicit scope decisions already made
- **No real-time ARI/AMI integration for now** — too complex to take on right now.
- **No full PJSIP realtime either** — also considered and explicitly ruled out as too much added complexity for the value it gives at this project's scale.
- **Chosen approach for "manage extensions from the website":** a single source of truth — an `extensions` table (and `departments` table) in the app's own database. When an extension is added/edited via the website, the backend (1) writes to that table, (2) regenerates the relevant block of `pjsip.conf` from it, (3) runs `pjsip reload` via a subprocess call. CDR stays separate — read-only from Asterisk's own CDR logging.
- **Confirmed tech stack: MySQL (already set up and working) + Django.** (Flask was considered earlier but Django is the final choice.)
- Known limitation to mention in the report: giving the Django app permission to run `pjsip reload`/shell commands is an accepted trade-off for a local single-machine practicum demo, not something that would fly as-is in production (would need PJSIP realtime or tightly scoped sudoers rules for that).

### Build order (phases)
1. **Phase 1 — Core PBX** ✅ done (rebuilt cleanly on native Ubuntu)
2. **Phase 2 — CDR logging to MySQL** ✅ done (redone cleanly on native Ubuntu — see Section 5)
3. **Phase 3 — Django management website (extensions CRUD + CDR views)** ✅ done — custom frontend, live PJSIP sync, and staff/client login working (see Section 5)
4. **Phase 4 — Department structure** 🟡 allocation foundation done — departments, range-controlled extension allocation, and Shops exist; real JFP extensions still need to replace temporary demo extensions
5. **Phase 5 — IVR auto-attendant** 🟡 temporary demo done — final recording and department routing remain
6. **Phase 6 — Call queues** 🟡 dashboard queue sync done — queues and memberships are generated for every department; final agents and IVR routes remain
7. Phase 7 — Packet Tracer VLAN/QoS design doc (parallel, independent)
8. Phase 8 (stretch) — AMI/ARI live updates, Fail2ban/security hardening, polish

---

## 4. Environment Details (exact, current — native Ubuntu)

| Item | Value |
|---|---|
| Machine | Same laptop, now dual-boot (Windows / native Ubuntu) instead of Windows+VM |
| Ubuntu release | 25.10 "resolute" (per apt repo names seen in terminal output) |
| Ubuntu username | `ekhtiar` |
| Asterisk version | 22.5.2~dfsg+~cs6.15.60671435-1 (apt package) |
| Machine's real network IP | `10.5.50.252` on the current Wi-Fi (confirm with `ip a` — it changes when Wi-Fi/network changes) |
| Extension 1001 | "Smart SIP Phone" app, running natively on the same Ubuntu machine |
| Extension 1002 | Zoiper on Android; currently on a different network, so it cannot register until it returns to the same/routable network as the PBX |
| Firewall | `ufw` (native Ubuntu) — opened UDP 5060 (SIP) and UDP 10000–20000 (RTP) |
| MySQL | Installed via `apt install mysql-server`, running as `mysql.service` |
| MySQL ODBC driver | Installed via official `.deb` from dev.mysql.com (not available in apt repos) — **MySQL ODBC 26.7 Unicode Driver**, registered in `/etc/odbcinst.ini` |
| Django project location | `~/Desktop/jfp` (app name `pbx`) |
| Django version | 6.1, with `mysqlclient` 2.2.8 |
| Django DB | Shares the existing `asteriskcdr` MySQL database (via `asteriskuser`) rather than a separate one |
| Dashboard dev server | `python manage.py runserver 0.0.0.0:8000` → dashboard at `http://10.5.50.252:8000/` and admin at `/admin/` |

**Superseded (no longer accurate, kept for history):** the old VM-based environment table (Ubuntu Server 24.04 in VirtualBox, VM IP 192.168.0.242, Windows host IP 192.168.0.191 as a *separate* machine, MicroSIP on Windows) — see prior version of this doc if ever needed, but nothing there should be used going forward.

---

## 5. Current Status

### ✅ Phase 1 — Core PBX (native Ubuntu rebuild): DONE
Asterisk installed, `chan_sip` disabled, PJSIP transport + both endpoints configured with every known fix applied from day one (see Section 6). Dialplan working. Both extensions register and can call each other with working two-way audio, confirmed via live test calls.

### ✅ Phase 2 — CDR logging to MySQL: DONE
Redone cleanly on native Ubuntu, confirmed fully working end-to-end (test calls show up correctly with `calldate` populated). Path taken:
- MySQL server installed and running (`mysql.service`).
- Attempted `apt install odbc-mariadb` — **failed**: conflicts with `mysql-server` (MariaDB and MySQL packages can't coexist; `odbc-mariadb` pulls in `mariadb-common` which conflicts with the installed `mysql-server`). **Don't try this again — use MySQL's own driver instead.**
- MySQL's own ODBC driver (`mysql-connector-odbc`) is **not available via apt** on this Ubuntu release — downloaded the official `.deb` directly from `https://dev.mysql.com/downloads/connector/odbc/` (selected Ubuntu Linux 24.04 x86 64-bit; works fine despite the exact-version mismatch). Installed via `sudo apt install -y ./mysql-connector-odbc_26.7.1-1ubuntu24.04_amd64.deb` (`apt install ./file.deb`, not `dpkg -i`, so dependencies resolve automatically).
- **Driver path bug:** the installer's postinst script failed to detect the architecture (`dpkg-architecture: not found` during install), so it registered the driver in `/etc/odbcinst.ini` with a broken path (`/usr/lib//odbc/...`) instead of the real one. Found the actual file with `find / -name "libmyodbc26w.so" 2>/dev/null` → real path is `/usr/lib/x86_64-linux-gnu/odbc/`. Fixed by hand-correcting both `DRIVER=` lines in `/etc/odbcinst.ini`.
- Mixed up `/etc/odbcinst.ini` (driver registry) and `/etc/odbc.ini` (DSN/connection config) once — pasted the DSN block into the wrong file. Corrected.
- Confirmed DSN connects with `isql -v asterisk-connector asteriskuser changeme_cdr` → `Connected!`.
- `res_odbc.conf` and `cdr_adaptive_odbc.conf` configured (see Section 6) — **`alias start => calldate` included from the start**, so the calldate-NULL bug from the VM era never recurred.
- `res_odbc.so` / `cdr_adaptive_odbc.so` modules: CLI's `module load` reported "failed" but this was misleading — they were already auto-loaded at Asterisk startup. Confirmed actual state with `module show like odbc` (shows Running), not the load command's output.
- Final snag: `asteriskuser` MySQL account existed but password didn't match what was in `res_odbc.conf` (`Access denied`) — reset with `ALTER USER 'asteriskuser'@'localhost' IDENTIFIED BY 'changeme_cdr'; FLUSH PRIVILEGES;`. After that, CDR rows appeared correctly with `calldate` populated.

### ✅ Phase 3 — Django management website: CORE DONE

**Design:** `pjsip.conf` has one `#include pjsip_extensions.conf` line (old hand-written `[1001]`/`[1002]` blocks removed). Django fully owns and regenerates `pjsip_extensions.conf` from scratch from the `Extension` table every time something changes — never edits `pjsip.conf` directly.

**Generator command** — `pbx/management/commands/generate_pjsip.py`, a Django management command that:
1. Reads all `Extension` rows where `is_active=True`
2. Builds the full PJSIP endpoint/auth/aor text block per extension (same fields as the original hand-written config: `context=internal`, `disallow=all`, `allow=ulaw`, `force_rport=yes`, `rewrite_contact=yes`, `rtp_symmetric=yes`)
3. Writes it to `/etc/asterisk/pjsip_extensions.conf` via `subprocess.run(["sudo", "tee", ...])` (Django's own user can't write to `/etc/asterisk/` directly)
4. Runs `sudo asterisk -rx "pjsip reload"` via `subprocess.run`

Run manually with `python manage.py generate_pjsip`.

**Passwordless sudo setup** — needed so the website (running as the `ekhtiar` user) can write to `/etc/asterisk/` and reload Asterisk without a login prompt hanging the request. Set up in `/etc/sudoers.d/pjsip-generate`. Hit a real debugging saga getting this right:
- First attempt (unquoted `pjsip reload` in the sudoers rule) silently didn't match, because `subprocess.run(["sudo","asterisk","-rx","pjsip reload"])` passes `pjsip reload` as one argument, and sudoers needs it quoted (`"pjsip reload"`) to match that as a single arg rather than two separate ones.
- `sudo -k` (clear cached sudo credentials) was essential for getting a *real* test each time — without it, a cached session from minutes-earlier manual `sudo` use made broken rules look like they were working.
- `sudo -n <command>` (non-interactive) is a good diagnostic — fails instantly with a clear error instead of hanging on a prompt, useful for confirming a rule match/mismatch fast.
- Final working rule (in `/etc/sudoers.d/pjsip-generate`, permissions `0440`, owned by root — confirmed via `sudo visudo -c`):
  ```
  ekhtiar ALL=(root) NOPASSWD: /usr/bin/tee, /usr/sbin/asterisk
  ```
  **Note:** this ended up broader than originally planned (no argument restriction, vs. the originally-intended narrow scoping to the exact `tee`/`asterisk -rx "pjsip reload"` commands) — acceptable for a local single-user practicum demo, but if tightening this later, remember the quoting lesson above.

**Extra bug hit along the way:** while hand-removing the old `[1001]`/`[1002]` blocks from `pjsip.conf` earlier, the `[transport-udp]` block got accidentally deleted too (same file, easy to over-delete). This silently broke registration once extensions moved to the generated file — same root cause as historical Bug #4 (no PJSIP transport bound to port 5060). Fixed by re-adding the `[transport-udp]` block to the top of `pjsip.conf` (above the `#include` line).

**Auto-sync on Save** — the last piece making this a *real* "manage from the website" tool rather than "manually run a script after editing the database." Added a Django signal in `pbx/models.py`:
```python
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.management import call_command

@receiver(post_save, sender=Extension)
@receiver(post_delete, sender=Extension)
def sync_pjsip_on_change(sender, **kwargs):
    call_command('generate_pjsip')
```
and registered it in `pbx/apps.py`'s `ready()` method (`import pbx.models`) so Django actually loads the signal handler at startup. **Confirmed working:** saving or deleting an Extension in the Django admin now automatically regenerates the config and reloads Asterisk — no manual command needed.

**Confirmed end-to-end, live:** both softphones (Smart SIP Phone as 1001, Zoiper as 1002) re-registered against the DB-generated config and successfully completed a test call.

**Custom JFP TeleManage frontend — now complete:** Django templates with plain HTML/CSS only (no React/Vue/Node build tooling). Each page has its own CSS file:
- Dashboard (`/`) — department/extension statistics, calls today, missed calls, recent CDR activity, quick links (including IVR & Queue Management), and a live Department Queue Status table. The table lists every generated department queue, active member count, registered-agent count from `pjsip show contacts`, and a clear status (all registered, unregistered agents, no active agents, or PBX unavailable). Department names link to their detail pages.
- Call History (`/call-history/`) — CDR list with source, destination, status, and date filters; pagination at 20 records per page.
- Extensions (`/extensions/`) — search/filter, add, edit, and delete. Extension number and name are clickable and open `/extensions/<pk>/`, which shows extension identity/status, department, clear Registered/Unregistered/PBX-unavailable phone state, last call, total talk time, incoming/outgoing/answered call counts, and the latest 25 calls. Creation is department-first and allocates the next valid four-digit number automatically; saving/deleting synchronises PJSIP and department queues.
- Departments (`/departments/`) — search, add, edit, and delete. Department names are clickable and open `/departments/<pk>/`, which shows the generated queue name, assigned/active/registered agent counts, agent membership and registration state, and the latest 25 calls involving that department's extensions. Deleting a department keeps its extensions but marks them unassigned.
- **IVR & Queue Management (`/ivr-queues/`)** — one staff page shows the reserved `7000` Main IVR, the currently enabled main-IVR department menu choices, and direct department queue-access numbers. Staff can open Change for a department and set a unique single keypad digit (`0`–`9`) for the Main IVR plus a unique direct four-digit queue-access number. For example, Security can be moved from “press `1`” to “press `5`” without manually editing an Asterisk menu file. Leaving either field blank disables only that route; `7000` is the Main IVR and `2000` is reserved as the Shops range marker (Shop extensions start at `2001`), not a callable route. Saving regenerates the relevant route files and reloads the dialplan.
- System Status (`/system-status/`) — current PBX LAN address, MySQL state, Asterisk PJSIP state, and endpoint registration states. It uses a fixed `sudo -n /usr/sbin/asterisk -rx "pjsip show endpoints"` command; no ARI/AMI was added.
- **Authentication and roles:** `/login/` uses Django's standard session-based authentication. Staff/superuser accounts sign in with their Django username/password and are redirected to the management dashboard (`/`) with access to `/admin/`. The current admin username is `ekhtiar`; Django passwords cannot be recovered, so reset a forgotten one with `python manage.py changepassword ekhtiar`. `/logout/` ends the session.
- **Client accounts:** `ClientProfile` links a normal Django user to an optional shop/organization name and one extension. Every Shop extension receives a normal Django user and Client Profile whenever it is saved; this also repairs the missing-profile case for a Shop extension created before client provisioning was added. No separate client username/password setup is needed. The client signs in at `/login/` with the assigned **extension number** (for example `2001`) and that extension's **SIP password**. Admin can also inspect/edit Client Profiles under Django Admin → Client profiles; a client with no assigned extension sees a simple pending-service message.
- **Client portal:** shows only the client's own assigned extension using the same detailed view: department, active status, phone registration status, last call, total talk time, call totals, and the latest 25 calls. It intentionally has no PBX management controls or access to other extensions.
- **Client authentication implementation:** `pbx/auth_backends.py` validates a client login against the linked active Extension number and its SIP password. Migration `pbx.0003_clientprofile` is applied, and `python manage.py check` passes.
- `ALLOWED_HOSTS = ['*']` is deliberately used only for the local DEBUG-mode practicum/LAN demo.

**Extension allocation rule (implemented):** the dashboard's Add Extension form now asks for the department, not a number. A department range such as `1000s` represents `1001`–`1099`; Django assigns the next free number in that block (Security: `1001`, then `1002`, then `1003`). Existing extensions retain their department and number on the edit form, preventing cross-department reassignment. The Django admin no longer permits directly adding extensions, so allocation stays in this controlled workflow.

**Still open for Phase 3 polish:** tighten the broad sudoers rule.

### 🟡 Phase 4 — JFP department structure: ALLOCATION FOUNDATION DONE
The following department rows exist in Django. Adding an extension is department-first: the operator selects the department and Django assigns the next free number within its defined range. The extension number and department are locked on later edits, preventing a number from being assigned to an incompatible department.

| Department | Extension Range | First real extension |
|---|---|---|
| Security | 1000s | 1001 |
| Info Desk | 1100s | 1101 |
| Management | 1200s | 1201 |
| IT | 1300s | 1301 |
| Parking | 1400s | 1401 |
| Maintenance | 1500s | 1501 |
| Reception | 1600s | 1601 |
| Shops | 2000s | 2001 |

`Shops` was added for tenant/shop phones. It has its own generated `jfp-shops` queue, initially with no members; every active shop extension created from the dashboard is added automatically.

**Current dashboard extensions (observed 2026-09-05):** `1001`, `1002`, `1101`, `2001`, and `5001`. `1001`/`1002` are assigned to Security, `2001` is assigned to Shops, and `1101`/`5001` are unassigned. Do not delete tested demo extensions until replacement softphones/extensions have been tested. The generic `_XXXX` dialplan route means any active four-digit extension generated by Django can be called without adding another manual dialplan line.

### 🟡 Phase 5 — IVR: TEMPORARY DEMO DONE
- Extension `7000` is the Main IVR entry point, reachable from `[internal]`. The former `8000` Security queue test route was removed on 2026-09-08; Security is reached by its editable direct department route (default `1000`) or its editable Main IVR digit.
- Source-controlled configuration: `asterisk/jfp_ivr.conf`; installed copy: `/etc/asterisk/jfp_ivr.conf`.
- Current menu: `1` enters the generated Security queue; `2` dials `1001`; `3` dials `1002`; `4` dials `5001`.
- Temporary prompt: `/usr/share/asterisk/sounds/demo-welcome.wav`, created with `espeak-ng` and converted by `sox` to Asterisk-safe WAV (8 kHz, mono, 16-bit PCM). On this Debian-packaged Asterisk installation, `/usr/share/asterisk` is the configured data directory; `/var/lib/asterisk/sounds/` is not searched for sounds.
- Later replacement: overwrite that exact filename with Ekhtiar's own final WAV recording. `Background(demo-welcome)` deliberately uses the filename without `.wav`, so no dialplan change is needed.
- Missing/invalid input restarts the menu. Final version should route every department queue and use a custom welcome menu in English/Bengali as desired.
- **Editable department queue access added:** migration `pbx.0004_department_queue_extension` adds the nullable, unique `Department.queue_extension` field and initially derives zero-ending routes from valid range prefixes. `generate_department_routes.py` creates `/etc/asterisk/jfp_department_routes.conf`, containing explicit `[internal]` dialplan routes such as `1000 → Queue(jfp-security)` and `1200 → Queue(jfp-management)`. `asterisk/jfp_ivr.conf` includes this generated file. Live verification on 2026-09-08 confirmed `dialplan show 1000@internal` routes to `jfp-security` and `dialplan show 1200@internal` routes to `jfp-management` before the generic `_XXXX` pattern. **Final Shops exception:** `DepartmentForm` does not auto-derive a direct route for Shops, and the stored Shops `queue_extension` was cleared. Thus `2000` is only the `2000s` range marker; it is not an IVR, queue, or callable extension route. Shop extensions begin at `2001`.
- **Editable Main-IVR digits added:** migration `pbx.0005_department_ivr_option` adds nullable, unique `Department.ivr_option`. It starts Security at digit `1`. `generate_ivr_menu.py` writes `/etc/asterisk/jfp_ivr_menu.conf`, which is included inside `[jfp-ivr]`; it turns each saved digit into `Queue(jfp-<department>)`. The prior hard-coded choices `1 → Security`, `2 → 1001`, `3 → 1002`, and `4 → 5001` were removed from `jfp_ivr.conf`. Live verification on 2026-09-08 confirmed `dialplan show 1@jfp-ivr` runs `Queue(jfp-security)` and `7000@internal` continues to enter `[jfp-ivr]`.
- **Shop-extension entry from IVR added (2026-09-13):** `asterisk/jfp_ivr.conf` now contains `_XXXX → Goto(internal,${EXTEN},1)` inside `[jfp-ivr]`. Thus, after reaching `7000`, an external or internal caller may enter a Shop's actual four-digit extension such as `2001`. Exact generated department menu digits retain precedence. The final welcome audio must tell callers that they can enter a four-digit Shop extension.
- **Future external-calling dialplan added (2026-09-13):** `asterisk/jfp_external.conf` is installed as `/etc/asterisk/jfp_external.conf` and included by `jfp_ivr.conf`. It defines `[jfp-external]`, where either `s` or any received DID pattern (`_X.`) is routed to `Goto(jfp-ivr,7000,1)`. This is the future inbound route: a caller dials a provider-issued public DID, the provider sends the call over a SIP trunk, and Asterisk plays the JFP Main IVR. It also defines internal Bangladesh mobile patterns `_01XXXXXXXXX`, `_+8801XXXXXXXXX`, and `_008801XXXXXXXXX`, all of which route to `[jfp-outbound]` and attempt `Dial(PJSIP/${EXTEN}@jfp-sip-trunk,60)`. Live dialplan checks confirmed these patterns are loaded. They cannot complete until a real provider trunk endpoint exists, so this is safe as a code/dialplan implementation for the practicum.
- **Future SIP trunk template:** `asterisk/jfp_sip_trunk.conf.example` contains a complete provider-neutral PJSIP trunk template named `jfp-sip-trunk`, including endpoint, auth, AOR, optional registration, and provider-IP identify sections. It is deliberately **not installed or included in live `pjsip.conf`** because no DID/provider credentials exist. When a provider is acquired, replace every uppercase placeholder, install it as `/etc/asterisk/jfp_sip_trunk.conf`, add `#include jfp_sip_trunk.conf` to `/etc/asterisk/pjsip.conf`, then reload PJSIP. The provider must supply at minimum its SIP domain, authentication username/password or IP-auth method, public DID, expected outbound number format, and allowed signalling IP/CIDR. Do not use an unrestricted `0.0.0.0/0` identify match.
- **Callcentric trunk attempt (2026-09-23):** `/etc/asterisk/jfp_callcentric.conf` was created locally and included from `/etc/asterisk/pjsip.conf` (the credential-bearing file is intentionally not committed to the repository or documented here). It uses Callcentric account `17778037575`, server `sip.callcentric.net:5060` over UDP, codecs `ulaw,alaw`, RFC4733 DTMF, and inbound context `jfp-external`, which routes incoming trunk calls to Main IVR `7000`. The account's default Local extension is `100`; Callcentric's guide requires the full account number as the SIP identity rather than appending `100`. Asterisk loads the endpoint correctly, but `pjsip show registrations` reports `Rejected` and the Asterisk log records SIP `403 Forbidden`. Most likely next checks are Callcentric Preferences → Security IP Whitelist and Extensions → Local extension `100` registration/IP restrictions; allow the PBX's public IP or temporarily disable the restriction, then retry registration. A Callcentric account identity is not automatically a public PSTN DID, so mobile-to-PBX inbound calling still requires an assigned/active DID.

### 🟡 Phase 6 — CALL QUEUE: DASHBOARD SYNC DONE
- Queue name: `jfp-security`; Security's direct department access number defaults to `1000`.
- `pbx/management/commands/generate_queues.py` generates `/etc/asterisk/jfp_queues.conf` from the active extensions assigned to each Django department, then runs `queue reload all`. It is invoked automatically whenever an Extension or Department is saved/deleted.
- Security's editable Main IVR digit (initially `1`) and its direct department route (initially `1000`) use `Queue(jfp-security)`. With strategy `ringall`, all available active extensions assigned to Security ring together.
- `asterisk/jfp_queues.conf` is only a source-controlled example; the installed copy is Django-generated and must not be manually edited.
- Strategy is `ringall`; agent ring timeout is 20 seconds; caller queue limit is 30 seconds; `joinempty=no` prevents callers waiting when no agent is available.
- Confirmed after implementation: `1001` and `1002`, both assigned to Security in the dashboard, appear as members of `jfp-security`.
- Live verification after adding Shops: Django applied migration `pbx.0002_add_shops_department`, generated eight queues, and `jfp-shops` loaded successfully with no members. The next allocated numbers were verified as Security `1003` and Shops `2001`.
- Other department queues are generated too (`jfp-info-desk`, `jfp-management`, etc.); final IVR choices can route to them as the menu is expanded.
- **Live dashboard visibility added:** the dashboard's Department Queue Status panel derives each queue name using the same rule as `generate_queues.py`, counts active database-backed members, and checks currently registered SIP contacts using `sudo -n /usr/sbin/asterisk -rx "pjsip show contacts"`. The matching department detail page provides per-agent status.
- **Bulk Shops provisioning added (2026-09-23):** `python manage.py populate_shops --count 100` is idempotent and creates enough Shop extensions to reach the requested total, creates matching client profiles, and runs all four generators. It was executed successfully: Shops now contains 100 active extensions (`2001`–`2100`), 100 client profiles, and the generated `jfp-shops` queue contains the Shop members. Newly created Shop SIP passwords follow the local demo convention `shop<extension>`; the existing `2001` record was preserved. Source command: `pbx/management/commands/populate_shops.py`.

---

## 6. Working Configuration Files (native Ubuntu, current)

### `/etc/asterisk/modules.conf` (one line added among existing `noload =>` lines)
```ini
noload => chan_sip.so
```

### `/etc/asterisk/pjsip.conf` (current design)
```ini
[transport-udp]
type=transport
protocol=udp
bind=0.0.0.0:5060
#include pjsip_extensions.conf
```

`pjsip_extensions.conf` is generated from the Django `Extension` table; do not manually add endpoint blocks to `pjsip.conf`.

### `/etc/asterisk/jfp_callcentric.conf` (installed locally; credential redacted)

This provider-specific file contains the Callcentric registration, authentication, endpoint, AOR, and provider-IP identify sections. It is included by `pjsip.conf` and is **not** generated by Django. Keep the SIP password out of Git and out of this progress document. After changing provider settings, run `pjsip reload` and verify with `pjsip show registrations`, `pjsip show endpoint callcentric`, and the Asterisk log.

**⚠️ Security note (still unresolved):** `changeme1001` / `changeme1002` are placeholder passwords — still not changed. Do before final demo/report.

### `/etc/asterisk/extensions.conf` (bottom of file)
```ini
[internal]
; Makes the 7000 Main IVR reachable from internal phones.
include => jfp-ivr

; Route 7000 into the IVR before matching database-managed phone extensions.
; Without this exact route, 7000 matches _XXXX and Asterisk tries PJSIP/7000.
exten => 7000,1,Goto(jfp-ivr,7000,1)

; Supports all database-managed four-digit endpoints.
exten => _XXXX,1,Dial(PJSIP/${EXTEN},20)
 same => n,Hangup()
#include jfp_ivr.conf
```

### `/etc/asterisk/jfp_ivr.conf` and `/etc/asterisk/jfp_queues.conf`
The IVR is installed from `asterisk/jfp_ivr.conf`; use `dialplan reload` after edits. `jfp_queues.conf` is generated by `python manage.py generate_queues` and then reloaded automatically; do not manually edit its installed copy.

### `/etc/odbcinst.ini` (driver registrations — paths hand-corrected after the .deb's postinst script registered a broken path)
```ini
[MySQL ODBC 26.7 Unicode Driver]
DRIVER=/usr/lib/x86_64-linux-gnu/odbc/libmyodbc26w.so
UsageCount=1
[MySQL ODBC 26.7 ANSI Driver]
DRIVER=/usr/lib/x86_64-linux-gnu/odbc/libmyodbc26a.so
UsageCount=1
```

### `/etc/odbc.ini` (DSN — confirmed working)
```ini
[asterisk-connector]
Description = MySQL connection to Asterisk CDR
Driver = MySQL ODBC 26.7 Unicode Driver
Server = localhost
Database = asteriskcdr
Port = 3306
Socket = /var/run/mysqld/mysqld.sock
```

### `/etc/asterisk/res_odbc.conf` (applied and confirmed working)
```ini
[asterisk-connector]
enabled => yes
dsn => asterisk-connector
username => asteriskuser
password => changeme_cdr
pre-connect => yes
```

### `/etc/asterisk/cdr_adaptive_odbc.conf` (applied and confirmed working — calldate populates correctly)
```ini
[asterisk-connector]
connection=asterisk-connector
table=cdr
alias start => calldate
```

### CDR table schema (MySQL)
```sql
CREATE TABLE cdr (
  calldate DATETIME,
  clid VARCHAR(80),
  src VARCHAR(80),
  dst VARCHAR(80),
  dcontext VARCHAR(80),
  channel VARCHAR(80),
  dstchannel VARCHAR(80),
  lastapp VARCHAR(80),
  lastdata VARCHAR(80),
  duration INT,
  billsec INT,
  disposition VARCHAR(45),
  amaflags INT,
  accountcode VARCHAR(20),
  uniqueid VARCHAR(150),
  userfield VARCHAR(255)
);
```

---

## 7. Bugs Already Hit and Fixed (don't re-debug these)

### From the original VM-based build (historical, but the *lessons* still apply on native Ubuntu):
1. **Ubuntu Server installer crashing on `netplan apply`** — VM-specific (VirtualBox adapter not enabled before install). Not applicable now that there's no VM.
2. **Terminal paste unreliable** — workaround was typing configs manually. Worth re-testing on native Ubuntu (may not be an issue anymore), but hasn't been revisited.
3. **MicroSIP "Wrong password" / chan_sip intercepting registration** — root cause: `chan_sip` loaded alongside `res_pjsip`, grabbing port 5060 first. **Fix (carried forward and applied from day one on native Ubuntu):** `noload => chan_sip.so` in `modules.conf`, plus a **full service restart** (`systemctl restart asterisk`, not just `asterisk -rvvv`).
4. **No PJSIP transport bound to port 5060** — fix (`[transport-udp]` block) applied from day one on native Ubuntu.
5. **One-directional calling caused by MicroSIP registering via the stale VirtualBox Host-Only Adapter IP (192.168.56.1)** instead of the real LAN IP — fixed with `force_rport=yes` + `rewrite_contact=yes` on the **endpoint** (not AOR). **This entire class of bug should no longer occur on native Ubuntu**, since there's no VirtualBox virtual adapter creating a second/wrong IP anymore.
6. **`403 Forbidden` / max_contacts exceeded on re-registration** — fixed with `remove_existing=yes` on the AOR. Applied from day one on native Ubuntu.
7. **Windows Firewall blocking inbound RTP** — Windows-specific, not applicable natively; native Ubuntu uses `ufw` instead (opened UDP 5060 + UDP 10000–20000).
9. **One-directional audio (phone→laptop silent) caused by MicroSIP's SDP advertising the stale `192.168.56.1` address as the RTP destination** — fixed with `rtp_symmetric=yes` on the endpoint, *and* correcting MicroSIP's "Public Address" account setting away from the VirtualBox host-only IP to the real LAN IP. Not applicable going forward (no MicroSIP, no stale adapter on native Ubuntu) — but the general lesson (check `rtp_symmetric` if audio is one-directional) still applies to any future softphone.

### New, native-Ubuntu-specific bugs hit so far:
10. **`apt install mysql-server ... odbc-mariadb` failed** — MariaDB and MySQL packages conflict; can't install both in one transaction (or at all, since `odbc-mariadb` depends on `libmariadb3` → `mariadb-common`, which conflicts with `mysql-server`). **Fix: don't use `odbc-mariadb` when running MySQL (not MariaDB) — use MySQL's own official Connector/ODBC driver instead, downloaded directly as a `.deb` from `dev.mysql.com`** (not available via apt on this Ubuntu release).
11. **`sudo cat file >> other_file` fails with Permission denied** — classic shell gotcha: the redirect (`>>`) is set up by the *shell* before `sudo` runs, so `sudo` in front of a command with a redirect doesn't make the redirect itself run as root. **Fix: use `sudo tee -a file < source_file`** instead, since `tee` (not the shell) does the writing and *it* runs as root.
12. **Wrong filename: created `extentions.conf` (typo, missing "s") instead of `extensions.conf`** — Asterisk silently loaded its own default/empty `extensions.conf` and never saw the custom `[internal]` context, causing "extension not found in context 'internal'" on every call attempt. **Fix:** always double check exact filenames (`ls | grep exten` before editing blind), merge stray file into the correctly-named one with `sudo tee -a`, delete the typo'd file.
13. **Pasted the ODBC DSN block into `/etc/odbcinst.ini` instead of `/etc/odbc.ini`** — these are two separate, similarly-named files (driver registry vs. DSN/connection definitions). Fixed by moving the block to the correct file.
14. **`mysql-connector-odbc` .deb registered a broken driver path** (`/usr/lib//odbc/...`, double slash, wrong directory) because its postinst script couldn't detect the system architecture (`dpkg-architecture: not found`). `isql` failed with "file not found". **Fix:** locate the real path with `find / -name "<driver>.so" 2>/dev/null`, then hand-correct the `DRIVER=` lines in `/etc/odbcinst.ini` to the real path (`/usr/lib/x86_64-linux-gnu/odbc/...`).
15. **`asterisk -rx "module load res_odbc.so"` reported "Unable to load module" / "failed"** — looked like a real error but wasn't. The module was already auto-loaded at Asterisk startup; the CLI's `module load` just fails (misleadingly) when a module is already running. **Always verify actual state with `module show like <name>`** (shows Running/Not Running) rather than trusting the load command's success/failure output.
16. **MySQL `Access denied for user 'asteriskuser'`** when testing the CDR table directly, even though the account and database both existed — password in `res_odbc.conf`/being typed didn't match the account's actual password (likely got out of sync during the earlier back-and-forth). **Fix:** `ALTER USER 'asteriskuser'@'localhost' IDENTIFIED BY 'changeme_cdr'; FLUSH PRIVILEGES;` to force it back to the known value.
17. **`python3 -m venv venv` failed** with "ensurepip is not available" — Ubuntu splits venv support into a separate package. **Fix:** `sudo apt install -y python3.14-venv` (version number matches whatever Python version is installed), then recreate the venv.
18. **`pip install mysqlclient` failed** to build — `pkg-config: not found` plus missing MySQL client dev headers. **Fix:** `sudo apt install -y python3-dev default-libmysqlclient-dev build-essential pkg-config`, then retry.
19. **`pjsip show endpoints` kept showing old removed endpoints (1001/1002) as "Unavailable"** even after they were fully removed from `pjsip.conf` and a plain `pjsip reload` was run — stale in-memory state, same lesson as historical Bug #3 (reload doesn't always fully clear removed config). **Fix:** full `sudo systemctl restart asterisk` instead of just `pjsip reload` when endpoints are removed (not just added/edited).
20. **Sudoers rule for the auto-sync script silently didn't match, still prompting for a password** — root cause: the rule was written with `pjsip reload` unquoted, but `subprocess.run(["sudo","asterisk","-rx","pjsip reload"])` passes `pjsip reload` as a single argument, which sudoers only matches correctly if quoted (`"pjsip reload"`) in the rule. **Debugging technique that helped:** `sudo -k` (clear cached credentials) before each test, and `sudo -n <command>` (non-interactive — fails instantly instead of prompting) to get an unambiguous match/no-match signal. **Fix:** put the quoted rule in its own file under `/etc/sudoers.d/` (permissions must be `0440`) rather than editing the main `/etc/sudoers` via `visudo` directly — cleaner and avoids ordering conflicts with the default `%sudo` group rule. Final working version ended up broadened to `ekhtiar ALL=(root) NOPASSWD: /usr/bin/tee, /usr/sbin/asterisk` (no argument restriction) rather than the originally-intended narrow scoping.
21. **`[transport-udp]` block accidentally deleted from `pjsip.conf`** while hand-removing the old `[1001]`/`[1002]` blocks (easy to over-delete when editing the same file) — broke all registration once the generated-config approach went live. Same root cause/fix as historical Bug #4: re-add the `[transport-udp]` block.

---

## 8. Useful Debugging Commands

```bash
# Enter the Asterisk console
sudo asterisk -rvvv

# Inside the console:
pjsip show endpoints
pjsip show endpoint 1001
pjsip show transports
pjsip reload
dialplan reload
dialplan show internal
dialplan show 7000@internal
dialplan show 1000@internal
queue show
queue show jfp-security-demo
module show like chan_sip     # "like" is required
pjsip set logger on
rtp set debug on              # live RTP packet logging — used to diagnose one-directional audio
exit

# From the shell:
sudo systemctl restart asterisk   # FULL restart — required after modules.conf changes
sudo systemctl status asterisk
sudo systemctl status mysql
sudo ufw status
ip a                              # find the machine's current real IP
isql -v asterisk-connector asteriskuser changeme_cdr   # test ODBC DSN
cat /etc/odbcinst.ini             # driver registry — don't confuse with odbc.ini
cat /etc/odbc.ini                 # DSN/connection config — don't confuse with odbcinst.ini

# Django project (from ~/Desktop/jfp, with venv activated)
source venv/bin/activate
python manage.py runserver 0.0.0.0:8000    # dev server, reachable from other devices
python manage.py generate_pjsip            # manually regen config + reload (auto-runs on Save now)
python manage.py migrate                   # apply model changes to the DB
python manage.py createsuperuser           # admin login

# Custom frontend routes
# /                 dashboard
# /extensions/      extension management
# /departments/     department management
# /call-history/    searchable CDR history
# /system-status/   PJSIP/MySQL/PBX status

# Sudoers debugging (for the passwordless-sudo sync mechanism)
sudo -k                            # clear cached sudo credentials — needed for a true test
sudo -n <command>                  # non-interactive — fails fast instead of prompting, confirms rule match
sudo visudo -c                     # validate sudoers syntax
sudo visudo -f /etc/sudoers.d/<name>   # safely edit a dedicated sudoers file
sudo -l                            # list your effective sudo rules
```

---

## 9. Working Style Notes (for whoever/whatever continues this)

- Ekhtiar prefers to build incrementally and understand each config line, not receive a giant finished config to paste blindly.
- Verify each step actually works (via CLI commands or a live test call) before moving to the next.
- Copy-paste reliability issue was VM/Windows-terminal-specific; hasn't been re-tested on native Ubuntu, may no longer be a problem.
- Screenshots have been a reliable way to share terminal/app output — reading the *exact* commands run (not just the output) has caught real mistakes before (typo'd filenames, wrong file edited, etc.) and should keep being checked closely.
- Config errors from Asterisk (`pjsip reload`, `dialplan reload`) are informative and worth reading closely.
- When something isn't working, check for the simple stuff first: exact filenames, which file was actually edited, whether a reload/restart actually happened — several bugs so far have been this class of mistake rather than a deep config problem.

---

## 10. Report and Diagram Handoff Specification

This section is deliberately written so a future AI can produce a practicum report and technical diagrams without guessing the system design. It describes the **implemented system**, not a production-scale future design. Do not claim that AMI, ARI, realtime PJSIP, cloud hosting, or production-grade privilege isolation were implemented; they were explicitly not part of this build.

### 10.1 Suggested report title and problem statement

**Suggested title:** *JFP TeleManage: A Department-Based Asterisk PBX and Django Management System for Jamuna Future Park.*

**Problem addressed:** A large shopping mall needs a structured internal communication system instead of isolated phones. Staff need departmental call routing, administrators need controlled extension/department management and call-history visibility, and shop tenants need a restricted view of their own telephone service. JFP TeleManage demonstrates this using an Asterisk PBX, MySQL CDR logging, and a Django web management layer.

**Primary objective:** Design and implement a working department-based IP-PBX prototype for Jamuna Future Park, with a web interface that can manage extensions and reflect changes in Asterisk.

**Specific objectives:**

- Configure Asterisk PJSIP extensions and enable successful SIP calling with two-way audio.
- Organize extensions into JFP departments and allocate numbers from controlled ranges.
- Generate Asterisk PJSIP and queue configuration from dashboard-managed data.
- Store and display Asterisk CDR call records through MySQL and Django.
- Provide separate staff-management and shop-client web access.
- Implement an IVR entry point and department call queues.
- Document a VLAN/QoS design in Cisco Packet Tracer separately from the live PBX.

### 10.2 System boundary, actors, and external components

| Actor/component | Role in the system | Main interactions |
|---|---|---|
| PBX administrator/staff user | Manages the telephony system through Django | Logs in; manages departments/extensions; views status, queues, CDR, extension and department details |
| Shop client/tenant | Has a restricted portal for one assigned shop extension | Logs in with extension number + SIP password; views only own phone/service and calls |
| SIP phone/softphone | A telephony endpoint, e.g. Smart SIP Phone or Zoiper | Registers with Asterisk; makes/receives calls; can dial direct extensions, `7000`, or configured department queue-access numbers such as `1000` and `1200`. `2000` is not callable; it is the Shops range marker. |
| External/internal caller | A caller entering the PBX call flow | Dials an extension, IVR, or queue entry point |
| Asterisk PBX | Telephony engine | Authenticates PJSIP endpoints; executes dialplan/IVR/queues; writes CDR records |
| Django application | Management and client web layer | Stores management data, authenticates users, generates configs, reads CDR, queries limited Asterisk status |
| MySQL | Persistent database | Holds Django application tables and Asterisk `cdr` table |
| MySQL ODBC driver / Asterisk ODBC modules | CDR integration layer | Sends Asterisk CDR fields to MySQL through the configured DSN |
| Cisco Packet Tracer | Documentation/design tool only | Represents proposed VLAN/QoS network; it is not connected to the live PBX |

### 10.3 Implemented architecture: components and interfaces

Use this information to create the main architecture/deployment diagram. Place **Asterisk, MySQL, and Django on one native Ubuntu laptop**. The laptop is dual-booted with Windows, but Windows is not a concurrent component of the running PBX. All live services run on Ubuntu.

| Source | Destination | Interface/protocol | Purpose |
|---|---|---|---|
| Staff browser | Django dashboard | HTTP, port `8000` during development | Management dashboard, status, CDR, extension and department operations |
| Shop-client browser | Django client portal | HTTP, port `8000` during development | Restricted account/service view |
| Django | MySQL | Django ORM / MySQL socket | Departments, extensions, Django users, ClientProfiles, and read-only CDR queries |
| Django | `/etc/asterisk/pjsip_extensions.conf` | Django management command + passwordless `sudo tee` | Regenerates active PJSIP extension blocks |
| Django | `/etc/asterisk/jfp_queues.conf` | Django management command + passwordless `sudo tee` | Regenerates department queues and memberships |
| Django | Asterisk CLI | `sudo asterisk -rx` | Runs `pjsip reload`, `queue reload all`, and read-only status commands |
| SIP endpoints | Asterisk | SIP/PJSIP over UDP `5060` | Registration, authentication, call signalling |
| SIP endpoints | Asterisk | RTP over UDP `10000–20000` | Voice media |
| Asterisk | MySQL | `cdr_adaptive_odbc` → ODBC DSN → MySQL | Writes call-detail records to `cdr` |
| Asterisk ↔ Callcentric | SIP trunk | SIP/PJSIP UDP `5060` (registration currently rejected with `403`) | Intended external inbound IVR entry and future outbound PSTN calls |

**Configuration ownership rule:** Django owns the generated extension and queue files. `pjsip.conf` contains the transport and `#include pjsip_extensions.conf`; manually writing endpoint blocks into `pjsip.conf` would bypass the source of truth. `jfp_queues.conf` is likewise generated from department memberships. The IVR source is maintained separately in `asterisk/jfp_ivr.conf` and installed as `/etc/asterisk/jfp_ivr.conf`.

### 10.4 Functional requirements (implemented unless marked planned)

| ID | Requirement | Status/evidence |
|---|---|---|
| FR-01 | Staff can log in to the management dashboard. | Implemented with Django session authentication and staff role check. |
| FR-02 | Shop clients can log in with extension number and that extension's SIP password. | Implemented by `ExtensionClientBackend` for active extensions linked to `ClientProfile`. |
| FR-03 | Staff can create, edit, search, filter, and delete extensions. | Implemented at `/extensions/`. |
| FR-04 | Extension number allocation is department/range controlled. | Implemented: e.g. `1000s` allocates `1001`–`1099`. |
| FR-05 | Saving/deleting an extension updates the Asterisk PJSIP configuration. | Implemented by Django signal → `generate_pjsip` → PJSIP reload. |
| FR-06 | Staff can create, edit, search, and delete departments. | Implemented at `/departments/`. |
| FR-07 | Every department has a generated Asterisk queue containing active assigned extensions. | Implemented by `generate_queues` → queue reload. |
| FR-08 | Staff can inspect extension details and call history. | Implemented at `/extensions/<pk>/`. |
| FR-09 | Staff can inspect department queue/agent details and departmental call history. | Implemented at `/departments/<pk>/`. |
| FR-10 | Staff dashboard shows queue member and SIP-registration state. | Implemented with `pjsip show contacts`. |
| FR-11 | Users can view/filter CDR records. | Implemented at `/call-history/`; CDR remains read-only. |
| FR-12 | The PBX provides a Main IVR entry point and editable department queue routes. | Implemented at `7000`, with configurable Main-IVR digits and direct department access numbers; final IVR audio is pending. |
| FR-13 | Shop clients can view only their own extension and call data. | Implemented; no management controls are exposed. |
| FR-14 | Call recording, emergency broadcast, conference bridge, final all-department IVR, and realtime AMI/ARI updates. | Planned/stretch scope; do not present as completed. |
| FR-15 | Connect an external SIP provider so public callers reach the Main IVR and internal users can call mobile numbers. | Callcentric configuration is loaded, but registration is currently rejected (`403`); inbound/outbound PSTN calling is not yet tested or complete. |

### 10.5 Non-functional requirements and constraints

- **Usability:** Plain responsive HTML/CSS dashboard pages are usable from a LAN browser; no Node/React build pipeline is required.
- **Access control:** Staff-only views use Django staff checks. Client users are redirected to their own portal and cannot access management pages.
- **Data integrity:** Department-first allocation locks the department during allocation to avoid assigning the same number to concurrent requests.
- **Availability:** The prototype depends on local Ubuntu services (Asterisk and MySQL) being active and the device being on a reachable LAN.
- **Security limitation:** SIP credentials are stored as extension data and Django has a local passwordless sudo allowance for `tee` and `asterisk`. This is accepted only for the single-machine practicum demonstration; it is not production-safe.
- **Scope limitation:** The dashboard is not realtime. PJSIP registration/queue state is refreshed when a relevant page is requested.
- **Network limitation:** Softphones must be on the same or a routable network as the PBX. The documented Zoiper device was temporarily on a different network and therefore could not register.

### 10.6 Data model / ERD specification

Use these entities and relationships for an ERD. Django's built-in `auth_user` table can be labelled **Django User** in the diagram.

| Entity | Important attributes | Relationships |
|---|---|---|
| Department | `id`, `name`, `extension_prefix` | One Department has zero or many Extensions. |
| Extension | `id`, `extension_number` (unique), `display_name`, `sip_password`, `is_active`, `created_at`, `updated_at`, `department_id` (nullable) | Many Extensions belong to zero or one Department; one Extension has zero or one ClientProfile. |
| Django User | Django standard identity fields including `username`, password hash, `is_staff`, `is_active` | One User has zero or one ClientProfile. Staff users manage the system; ordinary linked users are shop clients. |
| ClientProfile | `id`, `shop_name`, `user_id` (one-to-one), `extension_id` (one-to-one, nullable) | Links one shop client user to one optional Extension. |
| CDR (Asterisk/MySQL) | `uniqueid` (primary key), `calldate`, `src`, `dst`, `disposition`, `duration`, `billsec`, plus channel/application fields | Read-only from Django; calls are associated logically with Extensions by matching `src`/`dst`, not by database foreign keys. |

**ERD cardinalities:** `Department 1 ── 0..* Extension`; `Django User 1 ── 0..1 ClientProfile`; `Extension 1 ── 0..1 ClientProfile`. Draw CDR as a separate externally-written table with dotted logical links from `src`/`dst` to `Extension.extension_number` rather than an enforced FK.

### 10.7 Required diagrams and exact content

1. **System architecture/deployment diagram** — Include Staff Browser, Shop Client Browser, SIP Phones, Django, MySQL, Asterisk, generated config files, ODBC, and the indicated HTTP/SIP/RTP/ODBC interfaces from Section 10.3. Show Packet Tracer outside the live runtime boundary as a parallel design artefact.
2. **Use-case diagram** — Actors: Staff Administrator, Shop Client, SIP Phone/Caller. Staff use cases: sign in, manage departments, manage extensions, view extension details, view department/queue state, view/filter CDR, view system status. Shop Client use cases: sign in, view own extension state, view own call history, log out. SIP Phone/Caller use cases: register, direct call, access IVR, join queue. Asterisk is the system/component supporting phone use cases, not a human actor.
3. **Context-level DFD (Level 0)** — Central process: *JFP TeleManage System*. External entities: Staff Administrator, Shop Client, SIP Phone/Caller, Asterisk PBX, MySQL/ODBC. Flows: management requests/status, client credentials/service view, SIP/RTP call signalling/media, generated configuration/reload commands, CDR records, app data.
4. **Level-1 DFD** — Split the central process into: (1) Authentication and role routing, (2) Department/Extension management and allocation, (3) PJSIP/Queue configuration generation, (4) Call processing/IVR/queues in Asterisk, (5) CDR logging and call-history reporting, and (6) Queue/system status monitoring. Data stores: application tables, CDR table, generated PJSIP config, generated queue config.
5. **ERD** — Use Section 10.6 exactly; do not invent FKs from CDR to Extension.
6. **Extension provisioning sequence diagram** — Staff submits Add Extension → Django validates selected Department → transaction locks Department and allocates next valid number → saves Extension → signal calls `generate_pjsip` and `generate_queues` → generated files written → Asterisk reloads PJSIP/queues → staff receives success response → SIP phone can register using the assigned credentials.
7. **Call-flow sequence diagram** — SIP phone/caller registers/calls Asterisk → direct `_XXXX` dial either reaches `Dial(PJSIP/<extension>)`, or `7000` enters IVR → selected option routes to an extension or `Queue(jfp-security)` → available members ring → Asterisk writes final CDR through adaptive ODBC to MySQL → dashboard/client portal reads it later. Make clear that the current IVR has temporary routing/audio.
8. **Client-login sequence diagram** — Client enters extension number + SIP password → Django custom backend finds linked active ClientProfile/Extension → password comparison → Django session created → client dashboard reads only CDR where `src` or `dst` is the assigned extension.
9. **Optional network/VLAN/QoS diagram** — Mark as a proposed Packet Tracer topology, not the live deployment. It may contain separate Voice VLAN, Data VLAN, management/PBX segment, router/switch, and QoS prioritisation of RTP/SIP, but it must be described as a design recommendation unless independently implemented and tested.

### 10.8 Diagram relationship summary (safe text-to-diagram input)

```text
Staff Admin Browser ─HTTP→ Django Dashboard ─ORM→ MySQL
Shop Client Browser ─HTTP→ Django Client Portal ─ORM→ MySQL
Django Dashboard ─sudo tee→ Generated PJSIP/Queue Files ─reload CLI→ Asterisk
SIP Phones ─SIP UDP 5060 / RTP UDP 10000-20000→ Asterisk
Asterisk ─ODBC CDR→ MySQL CDR Table
Asterisk ─PJSIP contacts / queue state→ Django status pages (read-only CLI query)
Packet Tracer VLAN/QoS design ── parallel documentation only; not connected to live PBX
```

### 10.9 Test cases/results to include in the report

Create a test-results table with columns: Test ID, Feature, Steps, Expected Result, Actual Result, Status, Evidence/Screenshot. These are the known suitable test cases:

| Test ID | Test scenario | Known result to report |
|---|---|---|
| T-01 | Register Smart SIP Phone as `1001`. | Confirmed working during native-Ubuntu rebuild. |
| T-02 | Register Zoiper as `1002` on a routable/same network. | Confirmed working when network reachable. |
| T-03 | Make a `1001` ↔ `1002` call. | Confirmed two-way call/audio and CDR creation. |
| T-04 | Create/edit/delete an extension in dashboard. | Config regeneration and PJSIP reload are automatic. Capture dashboard success message and Asterisk endpoint result. |
| T-05 | Create a Shop extension and use its extension number/SIP password at `/login/`. | Client account/profile is provisioned; portal restricts data to that extension. `2001` was repaired and login verified. |
| T-06 | Open an extension detail page. | Shows registration state, last call, talk time, totals, and recent CDR. |
| T-07 | Open a department detail page. | Shows generated queue, agent registration/membership, and department calls. |
| T-08 | Open dashboard Queue Status panel. | Shows all generated queues and live registered/active member counts. |
| T-09 | Dial `7000` and choose a current menu option. | Temporary IVR prompt/routing operates; document exact result from final test. |
| T-10 | Dial the configured Security direct route (initially `1000`) with available Security members. | Enters generated Security queue and rings active agents using `ringall`. |
| T-11 | Register the Callcentric trunk and place an external test call. | Endpoint loads, but registration currently returns `Rejected` / SIP `403`; investigate provider IP whitelist and extension restrictions before retesting. |

### 10.10 Evidence/screenshots to collect before submission

- Asterisk CLI: `pjsip show endpoints`, `pjsip show contacts`, `queue show`, and a completed CDR row/query.
- Softphone registration screen(s) and a successful test-call screen.
- Dashboard overview with Queue Status panel.
- Extension list and one extension-detail page.
- Department list and one department-detail page.
- Client login and the restricted client portal for a Shop extension.
- Call-history filters/results page.
- IVR/queue terminal output or phone screenshots.
- Packet Tracer topology screenshot, clearly labelled **proposed/design documentation** if it remains unconnected to the live PBX.

### 10.11 Academic details that are intentionally not in this repository

A future AI can write the technical report from this file, but these facts must be supplied by Ekhtiar or the practicum instructions before generating the final document: exact report format/template, course/practicum title and code, internship organization and dates, supervisor name/designation, student ID/semester/department, required page/word count, required citation style, whether Bangla is required, and which screenshots/Packet Tracer artefacts are available. The report must also distinguish **implemented and tested** features from **planned/stretch** features listed above.

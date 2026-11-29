from datetime import date
from functools import wraps
import re
import socket
import subprocess

from django.core.paginator import Paginator
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import connection, transaction
from django.db.models import Q, Sum
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect
from django.shortcuts import render
from django.utils import timezone

from .forms import (
    DepartmentForm,
    ExtensionCreateForm,
    ExtensionEditForm,
    IvrQueueForm,
    TeleManageLoginForm,
    next_extension_number,
)
from .models import CallDetailRecord, ClientProfile, Department, Extension
from .management.commands.generate_queues import queue_name


def staff_required(view):
    """Keep management pages private and send signed-in clients home."""
    @wraps(view)
    @login_required
    def wrapped_view(request, *args, **kwargs):
        if not request.user.is_staff:
            return redirect("client_dashboard")
        return view(request, *args, **kwargs)
    return wrapped_view


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard" if request.user.is_staff else "client_dashboard")

    form = TeleManageLoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        return redirect("dashboard" if user.is_staff else "client_dashboard")
    return render(request, "pbx/login.html", {"form": form})


@login_required
def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def client_dashboard(request):
    if request.user.is_staff:
        return redirect("dashboard")

    profile, _ = ClientProfile.objects.get_or_create(user=request.user)
    extension = profile.extension
    if not extension:
        return render(request, "pbx/client_dashboard.html", {"profile": profile})

    context = _extension_detail_context(
        extension, include_endpoint_state=True, recent_call_limit=10
    )
    context.update({"profile": profile, "is_client_view": True})
    return render(request, "pbx/extension_detail.html", context)


@login_required
def client_call_history(request):
    if request.user.is_staff:
        return redirect("dashboard")

    profile, _ = ClientProfile.objects.get_or_create(user=request.user)
    if not profile.extension:
        return redirect("client_dashboard")

    calls = CallDetailRecord.objects.filter(
        Q(src=profile.extension.extension_number)
        | Q(dst=profile.extension.extension_number)
    )
    paginator = Paginator(calls, 20)
    return render(request, "pbx/client_call_history.html", {
        "extension": profile.extension,
        "page_obj": paginator.get_page(request.GET.get("page")),
    })


@staff_required
def dashboard(request):
    today = timezone.localdate()
    today_calls = CallDetailRecord.objects.filter(calldate__date=today)
    calls_today = today_calls.count()
    answered_calls_today = today_calls.filter(disposition="ANSWERED").count()
    missed_calls_today = calls_today - answered_calls_today
    registration_states, asterisk_available = _pjsip_registration_states()
    queue_rows = []
    departments = Department.objects.order_by("name").prefetch_related("extension_set")
    for department in departments:
        active_members = [
            extension for extension in department.extension_set.all()
            if extension.is_active
        ]
        registered_count = sum(
            registration_states.get(extension.extension_number, "").casefold() == "avail"
            for extension in active_members
        )
        if not active_members:
            status, status_class = "No active agents", "neutral"
        elif not asterisk_available:
            status, status_class = "PBX unavailable", "neutral"
        elif registered_count == len(active_members):
            status, status_class = "All agents registered", "good"
        else:
            status = f"{len(active_members) - registered_count} agent(s) unregistered"
            status_class = "warning"
        queue_rows.append({
            "department": department,
            "queue_name": queue_name(department.name),
            "member_count": len(active_members),
            "registered_count": registered_count,
            "status": status,
            "status_class": status_class,
        })

    context = {
        "department_count": Department.objects.count(),
        "extension_count": Extension.objects.count(),
        "active_extension_count": Extension.objects.filter(is_active=True).count(),
        "calls_today": calls_today,
        "answered_calls_today": answered_calls_today,
        "missed_calls_today": missed_calls_today,
        "answered_percentage": round((answered_calls_today / calls_today) * 100) if calls_today else 0,
        "recent_calls": CallDetailRecord.objects.all()[:8],
        "queue_rows": queue_rows,
        "asterisk_available": asterisk_available,
    }
    return render(request, "pbx/dashboard.html", context)


@staff_required
def call_history(request):
    calls = CallDetailRecord.objects.all()
    source = request.GET.get("source", "").strip()
    destination = request.GET.get("destination", "").strip()
    disposition = request.GET.get("disposition", "").strip()
    call_date = request.GET.get("date", "").strip()

    if source:
        calls = calls.filter(src__icontains=source)
    if destination:
        calls = calls.filter(dst__icontains=destination)
    if disposition:
        calls = calls.filter(disposition=disposition)
    if call_date:
        try:
            calls = calls.filter(calldate__date=date.fromisoformat(call_date))
        except ValueError:
            call_date = ""

    paginator = Paginator(calls, 20)
    page_obj = paginator.get_page(request.GET.get("page"))
    context = {
        "page_obj": page_obj,
        "call_count": paginator.count,
        "dispositions": CallDetailRecord.objects.exclude(disposition="").order_by("disposition").values_list("disposition", flat=True).distinct(),
        "filters": {
            "source": source,
            "destination": destination,
            "disposition": disposition,
            "date": call_date,
        },
    }
    return render(request, "pbx/call_history.html", context)


@staff_required
def extension_list(request):
    search_query = request.GET.get("q", "").strip()
    department_id = request.GET.get("department", "").strip()
    extensions = Extension.objects.select_related("department").order_by("extension_number")

    if search_query:
        extensions = extensions.filter(
            Q(extension_number__icontains=search_query)
            | Q(display_name__icontains=search_query)
        )
    if department_id:
        extensions = extensions.filter(department_id=department_id)

    return render(request, "pbx/extensions.html", {
        "extensions": extensions,
        "departments": Department.objects.order_by("extension_prefix", "name"),
        "filters": {"q": search_query, "department": department_id},
    })


def _extension_detail_context(extension, include_endpoint_state, recent_call_limit=25):
    """Build the safe, useful detail view shared by staff and a client."""
    calls = CallDetailRecord.objects.filter(
        Q(src=extension.extension_number) | Q(dst=extension.extension_number)
    )
    registration_label = "Not checked"
    registration_hint = "Registration status is not available."
    if include_endpoint_state:
        registration_states, asterisk_available = _pjsip_registration_states()
        if not asterisk_available:
            registration_label = "PBX unavailable"
            registration_hint = "Asterisk could not be reached to check this phone."
        elif registration_states.get(extension.extension_number, "").casefold() == "avail":
            registration_label = "Registered"
            registration_hint = "A SIP phone is currently connected to this extension."
        else:
            registration_label = "Unregistered"
            registration_hint = "No SIP phone is currently connected to this extension."

    total_duration = calls.aggregate(total=Sum("billsec"))["total"] or 0

    return {
        "extension": extension,
        "recent_calls": calls[:recent_call_limit],
        "total_calls": calls.count(),
        "inbound_calls": calls.filter(dst=extension.extension_number).count(),
        "outbound_calls": calls.filter(src=extension.extension_number).count(),
        "answered_calls": calls.filter(disposition="ANSWERED").count(),
        "last_call": calls.first(),
        "total_duration": _duration_label(total_duration),
        "registration_label": registration_label,
        "registration_hint": registration_hint,
    }


@staff_required
def extension_detail(request, pk):
    extension = get_object_or_404(Extension.objects.select_related("department"), pk=pk)
    return render(
        request,
        "pbx/extension_detail.html",
        _extension_detail_context(extension, include_endpoint_state=True),
    )


@staff_required
def extension_create(request):
    form = ExtensionCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        # Lock the department while allocating its next serial number, so two
        # simultaneous dashboard requests cannot receive the same extension.
        with transaction.atomic():
            department = Department.objects.select_for_update().get(
                pk=form.cleaned_data["department"].pk
            )
            extension = form.save(commit=False)
            extension.department = department
            extension.extension_number = next_extension_number(department)
            extension.save()
        messages.success(request, f"Extension {extension.extension_number} was created and synced to Asterisk.")
        return redirect("extension_list")
    return render(request, "pbx/extension_form.html", {
        "form": form,
        "page_title": "Add Extension",
        "submit_label": "Create Extension",
    })


@staff_required
def extension_edit(request, pk):
    extension = get_object_or_404(Extension, pk=pk)
    form = ExtensionEditForm(request.POST or None, instance=extension)
    if request.method == "POST" and form.is_valid():
        extension = form.save()
        messages.success(request, f"Extension {extension.extension_number} was updated and synced to Asterisk.")
        return redirect("extension_list")
    return render(request, "pbx/extension_form.html", {
        "form": form,
        "extension": extension,
        "department_name": extension.department.name if extension.department else "Unassigned",
        "page_title": f"Edit Extension {extension.extension_number}",
        "submit_label": "Save Changes",
    })


@staff_required
def extension_delete(request, pk):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    extension = get_object_or_404(Extension, pk=pk)
    extension_number = extension.extension_number
    extension.delete()
    messages.success(request, f"Extension {extension_number} was deleted and Asterisk was synced.")
    return redirect("extension_list")


@staff_required
def department_list(request):
    search_query = request.GET.get("q", "").strip()
    departments = Department.objects.order_by("extension_prefix", "name")
    if search_query:
        departments = departments.filter(
            Q(name__icontains=search_query) | Q(extension_prefix__icontains=search_query)
        )
    return render(request, "pbx/departments.html", {
        "departments": departments,
        "search_query": search_query,
    })


@staff_required
def department_detail(request, pk):
    department = get_object_or_404(Department, pk=pk)
    extensions = department.extension_set.order_by("extension_number")
    active_extensions = extensions.filter(is_active=True)
    extension_numbers = list(extensions.values_list("extension_number", flat=True))
    calls = CallDetailRecord.objects.filter(
        Q(src__in=extension_numbers) | Q(dst__in=extension_numbers)
    )
    registration_states, asterisk_available = _pjsip_registration_states()
    registered_numbers = {
        number for number in active_extensions.values_list("extension_number", flat=True)
        if registration_states.get(number, "").casefold() == "avail"
    }

    return render(request, "pbx/department_detail.html", {
        "department": department,
        "extensions": extensions,
        "queue_name": queue_name(department.name),
        "active_extension_count": active_extensions.count(),
        "registered_numbers": registered_numbers,
        "registered_agent_count": len(registered_numbers),
        "asterisk_available": asterisk_available,
        "call_count": calls.count(),
        "answered_call_count": calls.filter(disposition="ANSWERED").count(),
        "recent_calls": calls[:25],
    })


@staff_required
def ivr_queue_list(request):
    departments = Department.objects.order_by("queue_extension", "name").prefetch_related("extension_set")
    return render(request, "pbx/ivr_queues.html", {
        "departments": departments,
        "system_routes": [
            {
                "number": "7000",
                "name": "Main IVR",
                "destination": "jfp-ivr menu",
                "description": "Plays the JFP welcome prompt and waits for a caller's menu choice.",
            },
        ],
        "ivr_departments": departments.exclude(ivr_option__isnull=True).exclude(ivr_option="").order_by("ivr_option"),
    })


@staff_required
def ivr_queue_edit(request, pk):
    department = get_object_or_404(Department, pk=pk)
    form = IvrQueueForm(request.POST or None, instance=department)
    if request.method == "POST" and form.is_valid():
        department = form.save()
        if department.queue_extension:
            messages.success(
                request,
                f"{department.name} queue is now reachable at {department.queue_extension}.",
            )
        else:
            messages.success(request, f"Direct queue access was disabled for {department.name}.")
        return redirect("ivr_queue_list")
    return render(request, "pbx/ivr_queue_form.html", {
        "form": form,
        "department": department,
    })


@staff_required
def department_create(request):
    form = DepartmentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        department = form.save()
        messages.success(request, f"{department.name} department was created.")
        return redirect("department_list")
    return render(request, "pbx/department_form.html", {
        "form": form,
        "page_title": "Add Department",
        "submit_label": "Create Department",
    })


@staff_required
def department_edit(request, pk):
    department = get_object_or_404(Department, pk=pk)
    form = DepartmentForm(request.POST or None, instance=department)
    if request.method == "POST" and form.is_valid():
        department = form.save()
        messages.success(request, f"{department.name} department was updated.")
        return redirect("department_list")
    return render(request, "pbx/department_form.html", {
        "form": form,
        "department": department,
        "page_title": f"Edit {department.name}",
        "submit_label": "Save Changes",
    })


@staff_required
def department_delete(request, pk):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    department = get_object_or_404(Department, pk=pk)
    department_name = department.name
    extension_count = department.extension_set.count()
    department.delete()
    if extension_count:
        messages.success(request, f"{department_name} was deleted. Its {extension_count} extension(s) are now unassigned.")
    else:
        messages.success(request, f"{department_name} was deleted.")
    return redirect("department_list")


def _local_ip_address():
    """Return the LAN address used by the default route, without sending traffic."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("10.255.255.255", 1))
            return sock.getsockname()[0]
    except OSError:
        return "Unavailable"


def _pjsip_endpoint_states():
    """Read endpoint states from Asterisk using the fixed permitted CLI command."""
    try:
        result = subprocess.run(
            ["sudo", "-n", "/usr/sbin/asterisk", "-rx", "pjsip show endpoints"],
            capture_output=True,
            check=True,
            text=True,
            timeout=8,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
        return {}, False

    endpoint_pattern = re.compile(
        r"^\s*Endpoint:\s+(\S+)\s+(.+?)\s+\d+\s+of\s+\S+", re.MULTILINE
    )
    return dict(endpoint_pattern.findall(result.stdout)), True


def _pjsip_registration_states():
    """Return PJSIP contact availability keyed by extension/AOR number."""
    try:
        result = subprocess.run(
            ["sudo", "-n", "/usr/sbin/asterisk", "-rx", "pjsip show contacts"],
            capture_output=True,
            check=True,
            text=True,
            timeout=8,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
        return {}, False

    contact_pattern = re.compile(
        r"^\s*Contact:\s+(\S+)/\S+\s+\S+\s+(\S+)", re.MULTILINE
    )
    return dict(contact_pattern.findall(result.stdout)), True


def _duration_label(seconds):
    """Turn CDR billable seconds into a compact human-readable duration."""
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    parts = []
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    return " ".join(parts + [f"{seconds}s"])


@staff_required
def system_status(request):
    endpoint_states, asterisk_available = _pjsip_endpoint_states()
    extensions = Extension.objects.filter(is_active=True).order_by("extension_number")
    endpoint_rows = [
        {
            "number": extension.extension_number,
            "name": extension.display_name,
            "state": endpoint_states.get(extension.extension_number, "Not loaded"),
        }
        for extension in extensions
    ]

    try:
        connection.ensure_connection()
        database_available = True
    except Exception:
        database_available = False

    return render(request, "pbx/system_status.html", {
        "pbx_ip": _local_ip_address(),
        "asterisk_available": asterisk_available,
        "database_available": database_available,
        "endpoint_rows": endpoint_rows,
        "active_endpoint_count": len(endpoint_rows),
    })

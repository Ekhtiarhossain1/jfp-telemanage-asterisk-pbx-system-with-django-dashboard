import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from .models import Department, Extension


class TeleManageLoginForm(AuthenticationForm):
    """One form for staff credentials and client extension credentials."""

    username = forms.CharField(
        label="Admin username or client extension",
        widget=forms.TextInput(attrs={"autofocus": True, "placeholder": "e.g. ekhtiar or 2001"}),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password", "placeholder": "Your password"}),
    )


RANGE_LABEL_PATTERN = re.compile(r"^(\d{4})s$", re.IGNORECASE)


def department_extension_bounds(department):
    """Return the inclusive 100-number block represented by a label like 1000s."""
    match = RANGE_LABEL_PATTERN.fullmatch(department.extension_prefix.strip())
    if not match:
        raise ValidationError(
            f"{department.name} needs a range such as 1000s before extensions can be added."
        )
    range_start = int(match.group(1))
    return range_start + 1, range_start + 99


def next_extension_number(department):
    """Return the next unused serial number in the department's number block."""
    first_number, last_number = department_extension_bounds(department)
    used_numbers = {
        int(number)
        for number in Extension.objects.filter(
            extension_number__regex=r"^[0-9]{4}$"
        ).values_list("extension_number", flat=True)
        if first_number <= int(number) <= last_number
    }
    for number in range(first_number, last_number + 1):
        if number not in used_numbers:
            return str(number)
    raise ValidationError(f"{department.name}'s extension range is full.")


class ExtensionCreateForm(forms.ModelForm):
    class Meta:
        model = Extension
        fields = ("department", "display_name", "sip_password", "is_active")
        widgets = {
            "display_name": forms.TextInput(attrs={"placeholder": "e.g. Info Desk Counter"}),
            "sip_password": forms.PasswordInput(render_value=True, attrs={"placeholder": "SIP password"}),
        }

    def clean_department(self):
        department = self.cleaned_data["department"]
        department_extension_bounds(department)
        return department


class ExtensionEditForm(forms.ModelForm):
    """An extension keeps its assigned number and department after creation."""

    class Meta:
        model = Extension
        fields = ("display_name", "sip_password", "is_active")
        widgets = {
            "display_name": forms.TextInput(attrs={"placeholder": "e.g. Info Desk Counter"}),
            "sip_password": forms.PasswordInput(render_value=True, attrs={"placeholder": "SIP password"}),
        }


class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ("name", "extension_prefix", "queue_extension", "ivr_option")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Info Desk"}),
            "extension_prefix": forms.TextInput(attrs={"placeholder": "e.g. 1100s"}),
            "queue_extension": forms.TextInput(attrs={"placeholder": "e.g. 1100"}),
            "ivr_option": forms.TextInput(attrs={"placeholder": "e.g. 1"}),
        }

    def clean_extension_prefix(self):
        extension_prefix = self.cleaned_data["extension_prefix"].strip()
        if extension_prefix and (len(extension_prefix) != 5 or not extension_prefix[:4].isdigit() or extension_prefix[-1].lower() != "s"):
            raise forms.ValidationError("Use a four-digit range label ending in 's', such as 1100s.")
        return extension_prefix

    def clean_queue_extension(self):
        queue_extension = self.cleaned_data["queue_extension"].strip()
        if queue_extension and (len(queue_extension) != 4 or not queue_extension.isdigit()):
            raise forms.ValidationError("Use a four-digit queue access number, such as 1100.")
        if queue_extension == "7000":
            raise forms.ValidationError("7000 is reserved for the main IVR.")
        return queue_extension or None

    def clean_ivr_option(self):
        ivr_option = self.cleaned_data["ivr_option"].strip()
        if ivr_option and (len(ivr_option) != 1 or not ivr_option.isdigit()):
            raise forms.ValidationError("Use one keypad digit from 0 to 9, or leave it blank to disable this menu option.")
        return ivr_option or None

    def clean(self):
        cleaned_data = super().clean()
        # A department range such as 1200s defaults to its zero-ending queue
        # access number (1200), while still allowing an administrator to change it.
        if (
            not cleaned_data.get("queue_extension")
            and cleaned_data.get("name", "").casefold() != "shops"
        ):
            match = RANGE_LABEL_PATTERN.fullmatch(cleaned_data.get("extension_prefix", ""))
            if match:
                cleaned_data["queue_extension"] = match.group(1)
        return cleaned_data


class IvrQueueForm(forms.ModelForm):
    """Small, dedicated form for changing a department's queue access number."""

    class Meta:
        model = Department
        fields = ("queue_extension", "ivr_option")
        widgets = {
            "queue_extension": forms.TextInput(attrs={"placeholder": "e.g. 1200"}),
            "ivr_option": forms.TextInput(attrs={"placeholder": "e.g. 1"}),
        }

    def clean_queue_extension(self):
        queue_extension = self.cleaned_data["queue_extension"].strip()
        if queue_extension and (len(queue_extension) != 4 or not queue_extension.isdigit()):
            raise forms.ValidationError("Use a four-digit queue access number, such as 1200.")
        if queue_extension == "7000":
            raise forms.ValidationError("7000 is reserved for the main IVR.")
        return queue_extension or None

    def clean_ivr_option(self):
        ivr_option = self.cleaned_data["ivr_option"].strip()
        if ivr_option and (len(ivr_option) != 1 or not ivr_option.isdigit()):
            raise forms.ValidationError("Use one keypad digit from 0 to 9, or leave it blank to disable this menu option.")
        return ivr_option or None

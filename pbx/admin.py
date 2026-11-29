from django.contrib import admin
from .models import ClientProfile, Department, Extension


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "extension_prefix", "extension_count")
    search_fields = ("name", "extension_prefix")
    ordering = ("extension_prefix", "name")

    @admin.display(description="Extensions")
    def extension_count(self, obj):
        return obj.extension_set.count()


@admin.register(Extension)
class ExtensionAdmin(admin.ModelAdmin):
    list_display = (
        "extension_number",
        "display_name",
        "department",
        "is_active",
        "updated_at",
    )
    list_filter = ("is_active", "department")
    search_fields = ("extension_number", "display_name")
    ordering = ("extension_number",)
    readonly_fields = ("extension_number", "department", "created_at", "updated_at")
    list_select_related = ("department",)

    fieldsets = (
        ("Extension details", {
            "fields": ("extension_number", "display_name", "department", "is_active"),
        }),
        ("SIP credentials", {
            "fields": ("sip_password",),
            "description": "Saving regenerates the Asterisk PJSIP configuration and assigned department queue.",
        }),
        ("Record metadata", {
            "fields": ("created_at", "updated_at"),
        }),
    )

    def has_add_permission(self, request):
        """Allocation happens through the dashboard's department-first form."""
        return False


@admin.register(ClientProfile)
class ClientProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "shop_name", "extension")
    list_select_related = ("user", "extension")
    search_fields = ("user__username", "shop_name", "extension__extension_number")

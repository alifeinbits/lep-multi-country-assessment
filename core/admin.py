from django.contrib import admin

from .models import Country, CountryMembership


class ProvisioningAdmin(admin.ModelAdmin):
    """Keep control of tenant configuration and assignments with superusers."""

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(Country)
class CountryAdmin(ProvisioningAdmin):
    list_display = ("name", "code", "requires_registration_review")


@admin.register(CountryMembership)
class CountryMembershipAdmin(ProvisioningAdmin):
    list_display = ("user", "country", "role")
    list_filter = ("country", "role")

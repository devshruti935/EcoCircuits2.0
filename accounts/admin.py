from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from .models import User


@admin.action(description="Approve selected collectors")
def approve_collectors(modeladmin, request, queryset):
    queryset.filter(role=User.Role.COLLECTOR).update(is_approved=True)


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "email", "role", "phone", "postcode", "is_approved", "is_staff")
    list_filter = ("role", "is_approved", "is_staff")
    search_fields = ("username", "email", "phone", "postcode")
    actions = (approve_collectors,)
    fieldsets = DjangoUserAdmin.fieldsets + (("EcoCircuit profile", {"fields": ("role", "phone", "address", "postcode", "service_postcodes", "is_approved")}),)
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (("EcoCircuit profile", {"fields": ("role", "email", "phone", "address", "postcode", "service_postcodes", "is_approved")}),)

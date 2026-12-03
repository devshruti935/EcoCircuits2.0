from django.contrib import admin
from .models import PickupRequest


@admin.register(PickupRequest)
class PickupRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "waste_type", "postcode", "quantity", "estimated_weight_kg", "status", "collector", "created_at")
    list_filter = ("status", "waste_type", "postcode")
    search_fields = ("customer__username", "customer__email", "postcode", "pickup_address")
    readonly_fields = ("created_at",)

from django.contrib import admin
from .models import PickupCheckpoint, PickupRequest, RewardEntry, record_pickup_checkpoint


class PickupCheckpointInline(admin.TabularInline):
    model = PickupCheckpoint
    extra = 0
    can_delete = False
    readonly_fields = ("stage", "changed_by", "created_at")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(PickupRequest)
class PickupRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "waste_type", "postcode", "quantity", "estimated_weight_kg", "status", "collector", "created_at")
    list_filter = ("status", "waste_type", "postcode")
    search_fields = ("customer__username", "customer__email", "postcode", "pickup_address")
    readonly_fields = ("created_at",)
    inlines = (PickupCheckpointInline,)

    def save_model(self, request, obj, form, change):
        old_status = None
        if change:
            old_status = PickupRequest.objects.filter(pk=obj.pk).values_list("status", flat=True).first()
        super().save_model(request, obj, form, change)
        if old_status != obj.status:
            record_pickup_checkpoint(obj, request.user)


@admin.register(RewardEntry)
class RewardEntryAdmin(admin.ModelAdmin):
    list_display = ("customer", "pickup", "points", "created_at")
    search_fields = ("customer__username", "customer__email")
    readonly_fields = ("customer", "pickup", "points", "created_at")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PickupCheckpoint)
class PickupCheckpointAdmin(admin.ModelAdmin):
    list_display = ("pickup", "stage", "changed_by", "created_at")
    list_filter = ("stage", "created_at")
    readonly_fields = ("pickup", "stage", "changed_by", "created_at")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

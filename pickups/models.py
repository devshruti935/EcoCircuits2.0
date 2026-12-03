from django.conf import settings
from django.db import models


class PickupRequest(models.Model):
    class WasteType(models.TextChoices):
        PHONE = "phone", "Phones and tablets"
        COMPUTER = "computer", "Computers and accessories"
        APPLIANCE = "appliance", "Small appliances"
        CABLE = "cable", "Cables and chargers"
        BATTERY = "battery", "Batteries"
        OTHER = "other", "Other electronics"

    class Status(models.TextChoices):
        OPEN = "open", "Available"
        CLAIMED = "claimed", "Claimed by collector"
        PICKED_UP = "picked_up", "Picked up"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pickup_requests")
    collector = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="claimed_pickups")
    waste_type = models.CharField(max_length=16, choices=WasteType.choices)
    quantity = models.PositiveIntegerField(default=1)
    estimated_weight_kg = models.DecimalField(max_digits=7, decimal_places=2)
    pickup_address = models.TextField()
    postcode = models.CharField(max_length=20, db_index=True)
    preferred_datetime = models.DateTimeField()
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"Pickup #{self.pk} — {self.get_waste_type_display()} ({self.get_status_display()})"

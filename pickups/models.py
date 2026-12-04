from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from accounts.locations import INDIAN_STATES

REWARD_POINTS_PER_PICKUP = 10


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
        AT_FACILITY = "at_facility", "At local facility"
        RECYCLING = "recycling", "Recycling in progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pickup_requests")
    collector = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="claimed_pickups")
    waste_type = models.CharField(max_length=16, choices=WasteType.choices)
    quantity = models.PositiveIntegerField(default=1)
    estimated_weight_kg = models.DecimalField(max_digits=7, decimal_places=2)
    pickup_address = models.TextField()
    city = models.CharField(max_length=100, blank=True, default="")
    state = models.CharField(max_length=100, choices=INDIAN_STATES, blank=True, default="")
    postcode = models.CharField(
        "pincode", max_length=6, db_index=True,
        validators=[RegexValidator(r"\A[0-9]{6}\Z", "Enter a 6-digit pincode.")],
    )
    preferred_datetime = models.DateTimeField()
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"Pickup #{self.pk} — {self.get_waste_type_display()} ({self.get_status_display()})"


class PickupCheckpoint(models.Model):
    class Stage(models.TextChoices):
        REQUESTED = "requested", "Request received"
        ASSIGNED = "assigned", "Collector assigned"
        PICKED_UP = "picked_up", "Picked up"
        AT_FACILITY = "at_facility", "At local facility"
        RECYCLING = "recycling", "Recycling in progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    pickup = models.ForeignKey(PickupRequest, on_delete=models.CASCADE, related_name="checkpoints")
    stage = models.CharField(max_length=16, choices=Stage.choices)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at", "id")
        constraints = [models.UniqueConstraint(fields=("pickup", "stage"), name="unique_pickup_checkpoint_stage")]

    def __str__(self):
        return f"Pickup #{self.pickup_id}: {self.get_stage_display()}"


class RewardEntry(models.Model):
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reward_entries")
    pickup = models.OneToOneField(PickupRequest, on_delete=models.CASCADE, related_name="reward_entry")
    points = models.PositiveIntegerField(default=REWARD_POINTS_PER_PICKUP)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.points} points for pickup #{self.pickup_id}"


def award_completed_pickup(pickup):
    if pickup.status == PickupRequest.Status.COMPLETED:
        RewardEntry.objects.get_or_create(
            pickup=pickup,
            defaults={"customer_id": pickup.customer_id, "points": REWARD_POINTS_PER_PICKUP},
        )


def record_pickup_checkpoint(pickup, changed_by=None):
    stage_for_status = {
        PickupRequest.Status.OPEN: PickupCheckpoint.Stage.REQUESTED,
        PickupRequest.Status.CLAIMED: PickupCheckpoint.Stage.ASSIGNED,
        PickupRequest.Status.PICKED_UP: PickupCheckpoint.Stage.PICKED_UP,
        PickupRequest.Status.AT_FACILITY: PickupCheckpoint.Stage.AT_FACILITY,
        PickupRequest.Status.RECYCLING: PickupCheckpoint.Stage.RECYCLING,
        PickupRequest.Status.COMPLETED: PickupCheckpoint.Stage.COMPLETED,
        PickupRequest.Status.CANCELLED: PickupCheckpoint.Stage.CANCELLED,
    }
    checkpoint, created = PickupCheckpoint.objects.get_or_create(
        pickup=pickup,
        stage=stage_for_status[pickup.status],
        defaults={"changed_by": changed_by},
    )
    if not created and changed_by and checkpoint.changed_by_id is None:
        checkpoint.changed_by = changed_by
        checkpoint.save(update_fields=("changed_by",))
    return checkpoint, created

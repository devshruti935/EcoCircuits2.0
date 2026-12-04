from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import PickupRequest, award_completed_pickup, record_pickup_checkpoint


@receiver(post_save, sender=PickupRequest)
def add_reward_for_completed_pickup(sender, instance, **kwargs):
    award_completed_pickup(instance)
    if kwargs.get("created"):
        record_pickup_checkpoint(instance)

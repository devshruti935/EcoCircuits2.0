from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from accounts.models import User
from .forms import PickupRequestForm
from .models import PickupRequest


@login_required
def create_request(request):
    if request.user.role != User.Role.CUSTOMER:
        messages.error(request, "Pickup requests are created from customer accounts.")
        return redirect("dashboard")
    form = PickupRequestForm(request.POST or None, customer=request.user)
    if request.method == "POST" and form.is_valid():
        pickup = form.save(commit=False)
        pickup.customer = request.user
        pickup.save()
        messages.success(request, "Your pickup request is now visible to approved collectors serving that postcode.")
        return redirect("dashboard")
    return render(request, "pickup_form.html", {"form": form})


@login_required
@require_POST
def claim_request(request, request_id):
    if request.user.role != User.Role.COLLECTOR or not request.user.is_approved:
        messages.error(request, "Only approved collectors can claim pickup requests.")
        return redirect("dashboard")
    served_postcodes = request.user.service_postcode_list()
    changed = PickupRequest.objects.filter(
        pk=request_id, status=PickupRequest.Status.OPEN, collector__isnull=True,
        postcode__in=served_postcodes,
    ).update(collector=request.user, status=PickupRequest.Status.CLAIMED)
    if changed:
        messages.success(request, "You claimed this pickup. It is now assigned to you.")
    else:
        messages.error(request, "That request was already claimed or is outside your service area.")
    return redirect("dashboard")


@login_required
@require_POST
def update_pickup_status(request, request_id, status):
    if request.user.role != User.Role.COLLECTOR or not request.user.is_approved:
        messages.error(request, "Only approved collectors can update pickup status.")
        return redirect("dashboard")
    pickup = get_object_or_404(PickupRequest, pk=request_id, collector=request.user)
    allowed = {
        PickupRequest.Status.CLAIMED: PickupRequest.Status.PICKED_UP,
        PickupRequest.Status.PICKED_UP: PickupRequest.Status.COMPLETED,
    }
    next_status = allowed.get(pickup.status)
    if status != next_status:
        messages.error(request, "That status update is not available for this pickup.")
    else:
        PickupRequest.objects.filter(pk=pickup.pk, collector=request.user, status=pickup.status).update(status=next_status)
        messages.success(request, "Pickup status updated.")
    return redirect("dashboard")

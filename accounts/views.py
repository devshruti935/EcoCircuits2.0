from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Sum
from django.shortcuts import redirect, render
from django.utils import timezone
from .forms import ProfileForm, SignupForm
from .models import User


def home(request):
    return render(request, "home.html")


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(request, "Your account is ready. Add your contact and address details to continue.")
        return redirect("edit_profile")
    return render(request, "signup.html", {"form": form})


@login_required
def dashboard(request):
    if request.user.role == User.Role.ADMIN and request.user.is_staff:
        return redirect("staff_dashboard")
    if not request.user.profile_complete:
        messages.info(request, "Please complete your profile before continuing.")
        return redirect("edit_profile")
    from pickups.models import PickupRequest
    if request.user.role == User.Role.COLLECTOR:
        if request.user.is_approved:
            open_requests = PickupRequest.objects.filter(
                status=PickupRequest.Status.OPEN,
                postcode__in=request.user.service_postcode_list(),
            ).select_related("customer")
            claimed = PickupRequest.objects.filter(collector=request.user).select_related("customer")
            return render(request, "collector_dashboard.html", {"open_requests": open_requests, "claimed_requests": claimed})
        return render(request, "collector_dashboard.html", {"open_requests": [], "claimed_requests": [], "pending_approval": True})
    requests = PickupRequest.objects.filter(customer=request.user).prefetch_related("checkpoints").order_by("-created_at")
    from pickups.models import RewardEntry
    reward_points = RewardEntry.objects.filter(customer=request.user).aggregate(total=Sum("points"))["total"] or 0
    has_active_pickup = requests.filter(status__in=(PickupRequest.Status.CLAIMED, PickupRequest.Status.PICKED_UP, PickupRequest.Status.AT_FACILITY, PickupRequest.Status.RECYCLING)).exists()
    return render(request, "customer_dashboard.html", {"requests": requests, "reward_points": reward_points, "has_active_pickup": has_active_pickup})


@login_required
def edit_profile(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your profile has been updated.")
        return redirect("dashboard")
    return render(request, "profile.html", {"form": form})


@login_required
@user_passes_test(lambda user: user.is_staff and user.role == User.Role.ADMIN)
def staff_dashboard(request):
    from pickups.models import PickupRequest
    from pickups.models import RewardEntry
    context = {
        "pending_collectors": User.objects.filter(role=User.Role.COLLECTOR, is_approved=False).order_by("date_joined"),
        "open_requests": PickupRequest.objects.filter(status=PickupRequest.Status.OPEN).select_related("customer"),
        "recent_requests": PickupRequest.objects.select_related("customer", "collector")[:12],
        "customer_count": User.objects.filter(role=User.Role.CUSTOMER).count(),
        "collector_count": User.objects.filter(role=User.Role.COLLECTOR).count(),
        "request_count": PickupRequest.objects.count(),
        "points_awarded": RewardEntry.objects.aggregate(total=Sum("points"))["total"] or 0,
        "refreshed_at": timezone.now(),
    }
    return render(request, "staff_dashboard.html", context)


@login_required
@user_passes_test(lambda user: user.is_staff and user.role == User.Role.ADMIN)
def approve_collector(request, user_id):
    from django.shortcuts import get_object_or_404
    if request.method != "POST":
        return redirect("staff_dashboard")
    collector = get_object_or_404(User, pk=user_id, role=User.Role.COLLECTOR)
    if not collector.profile_complete:
        messages.error(request, "This collector must complete their contact, address, and service area before approval.")
        return redirect("staff_dashboard")
    collector.is_approved = True
    collector.save(update_fields=["is_approved"])
    messages.success(request, f"{collector.username} is approved to claim pickup requests.")
    return redirect("staff_dashboard")

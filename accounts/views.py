import secrets
from datetime import timedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.mail import send_mail
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import EmailOTPForm, ProfileForm, SavedAddressForm, SignupForm
from .models import EmailOTP, SavedAddress, User


def home(request):
    return render(request, "home.html")


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        request.session["pending_email_otp_user_id"] = user.pk
        try:
            issue_email_otp(user)
            messages.success(request, "We sent a 6-digit verification code to your email address.")
        except Exception:
            messages.error(request, "Your account was created, but we could not send the code. You can retry from the verification page.")
        return redirect("verify_email")
    return render(request, "signup.html", {"form": form})


def issue_email_otp(user):
    now = timezone.now()
    code = f"{secrets.randbelow(1_000_000):06d}"
    challenge, _ = EmailOTP.objects.get_or_create(
        user=user,
        defaults={"code_hash": "", "expires_at": now},
    )
    challenge.code_hash = make_password(code)
    challenge.expires_at = now + timedelta(minutes=10)
    challenge.attempts = 0
    challenge.last_sent_at = None
    challenge.verified_at = None
    challenge.save()
    send_mail(
        "Your EcoCircuits verification code",
        f"Your EcoCircuits verification code is {code}. It expires in 10 minutes. If you did not request this, you can ignore this email.",
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
    )
    challenge.last_sent_at = timezone.now()
    challenge.save(update_fields=("last_sent_at",))
    return challenge


def verify_email(request):
    user_id = request.session.get("pending_email_otp_user_id")
    user = User.objects.filter(pk=user_id, is_active=False).first() if user_id else None
    if not user:
        request.session.pop("pending_email_otp_user_id", None)
        messages.info(request, "Create an account to verify your email.")
        return redirect("signup")

    challenge = getattr(user, "email_otp", None)
    if not challenge:
        try:
            challenge = issue_email_otp(user)
        except Exception:
            challenge = None
    form = EmailOTPForm(request.POST or None)
    if request.method == "POST" and request.POST.get("action") == "resend":
        now = timezone.now()
        if challenge and challenge.last_sent_at and now - challenge.last_sent_at < timedelta(seconds=60):
            messages.error(request, "Please wait a minute before requesting another code.")
        else:
            try:
                issue_email_otp(user)
                messages.success(request, "A new verification code has been sent.")
            except Exception:
                messages.error(request, "We could not send the code. Please try again shortly.")
        return redirect("verify_email")

    if request.method == "POST" and request.POST.get("action") == "verify" and form.is_valid():
        challenge = getattr(user, "email_otp", None)
        if not challenge:
            messages.error(request, "Request a new code to continue.")
        elif challenge.verified_at:
            messages.info(request, "This email has already been verified. Please log in.")
            return redirect("login")
        elif timezone.now() >= challenge.expires_at:
            messages.error(request, "That code has expired. Request a new one.")
        elif challenge.attempts >= 5:
            messages.error(request, "Too many incorrect attempts. Request a new code.")
        else:
            challenge.attempts += 1
            if check_password(form.cleaned_data["code"], challenge.code_hash):
                challenge.verified_at = timezone.now()
                challenge.save(update_fields=("attempts", "verified_at"))
                user.is_active = True
                user.save(update_fields=("is_active",))
                request.session.pop("pending_email_otp_user_id", None)
                login(request, user, backend="django.contrib.auth.backends.ModelBackend")
                messages.success(request, "Your email is verified. Please complete your profile.")
                return redirect("edit_profile")
            challenge.save(update_fields=("attempts",))
            messages.error(request, "That code is incorrect. Check it and try again.")
    return render(request, "verify_email.html", {
        "form": form,
        "email": user.email,
        "can_resend": not challenge or not challenge.last_sent_at or timezone.now() - challenge.last_sent_at >= timedelta(seconds=60),
    })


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
    editing_details = request.GET.get("edit") == "details" or not request.user.profile_complete
    address_id = request.GET.get("address")
    address_instance = get_object_or_404(SavedAddress, pk=address_id, user=request.user) if address_id else None
    profile_form = ProfileForm(instance=request.user)
    address_form = SavedAddressForm(instance=address_instance)

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "profile":
            profile_form = ProfileForm(request.POST, instance=request.user)
            editing_details = True
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Your profile details have been saved.")
                return redirect("edit_profile")
        elif action == "saved_address":
            address_id = request.POST.get("address_id") or None
            address_instance = get_object_or_404(SavedAddress, pk=address_id, user=request.user) if address_id else None
            address_form = SavedAddressForm(request.POST, instance=address_instance)
            if address_form.is_valid():
                saved_address = address_form.save(commit=False)
                saved_address.user = request.user
                saved_address.save()
                messages.success(request, "Address saved.")
                return redirect("edit_profile")
    return render(request, "profile.html", {
        "profile_form": profile_form,
        "address_form": address_form,
        "editing_details": editing_details,
        "editing_address": bool(address_id) or request.GET.get("add_address") == "1" or request.POST.get("action") == "saved_address",
        "address_id": address_id,
        "saved_addresses": request.user.saved_addresses.all(),
    })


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

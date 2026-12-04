import re

from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError
from django.db import models
from .locations import INDIAN_STATES


class UserManager(DjangoUserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", User.Role.ADMIN)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        COLLECTOR = "collector", "Collector"
        ADMIN = "admin", "Admin"

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=12, choices=Role.choices, default=Role.CUSTOMER)
    phone = models.CharField(
        "phone number", max_length=10, blank=True, default="",
        validators=[RegexValidator(r"\A[0-9]{10}\Z", "Enter a 10-digit phone number.")],
    )
    address = models.TextField("full address", blank=True, default="")
    city = models.CharField(max_length=100, blank=True, default="")
    state = models.CharField(max_length=100, choices=INDIAN_STATES, blank=True, default="")
    postcode = models.CharField(
        "pincode", max_length=6, blank=True, default="",
        validators=[RegexValidator(r"\A[0-9]{6}\Z", "Enter a 6-digit pincode.")],
    )
    service_postcodes = models.TextField(
        "service area pincodes", blank=True,
        help_text="Enter each 6-digit pincode separated by commas.",
    )
    is_approved = models.BooleanField(default=False, help_text="Required before a collector can claim requests.")
    REQUIRED_FIELDS = ["email", "phone"]
    objects = UserManager()

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    def service_postcode_list(self):
        return [value.strip().upper().replace(" ", "") for value in self.service_postcodes.split(",") if value.strip()]

    def clean(self):
        super().clean()
        if self.role == self.Role.COLLECTOR and any(
            not re.fullmatch(r"[0-9]{6}", code) for code in self.service_postcode_list()
        ):
            raise ValidationError({"service_postcodes": "Enter each service area as a 6-digit pincode."})

    @property
    def profile_complete(self):
        if self.role == self.Role.ADMIN:
            return True
        details_present = bool(
            re.fullmatch(r"[0-9]{10}", self.phone.strip())
            and self.address.strip()
            and self.city.strip()
            and self.state
            and re.fullmatch(r"[0-9]{6}", self.postcode.strip())
        )
        if self.role == self.Role.COLLECTOR:
            codes = self.service_postcode_list()
            return details_present and bool(codes) and all(re.fullmatch(r"[0-9]{6}", code) for code in codes)
        return details_present


class SavedAddress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_addresses")
    label = models.CharField(max_length=80, default="Other address")
    address = models.TextField("full address")
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100, choices=INDIAN_STATES)
    postcode = models.CharField(
        "pincode", max_length=6,
        validators=[RegexValidator(r"\A[0-9]{6}\Z", "Enter a 6-digit pincode.")],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("label", "id")

    def __str__(self):
        return f"{self.label} — {self.city}"


class EmailOTP(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="email_otp")
    code_hash = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    last_sent_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"Email verification for {self.user.email}"

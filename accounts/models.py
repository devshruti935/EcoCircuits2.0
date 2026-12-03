from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.db import models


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
    phone = models.CharField(max_length=30, blank=True, default="")
    address = models.TextField(blank=True, default="")
    postcode = models.CharField(max_length=20, blank=True, default="")
    service_postcodes = models.TextField(blank=True, help_text="Collector service postcodes, separated by commas.")
    is_approved = models.BooleanField(default=False, help_text="Required before a collector can claim requests.")
    REQUIRED_FIELDS = ["email", "phone"]
    objects = UserManager()

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    def service_postcode_list(self):
        return [value.strip().upper().replace(" ", "") for value in self.service_postcodes.split(",") if value.strip()]

    @property
    def profile_complete(self):
        if self.role == self.Role.ADMIN:
            return True
        details_present = bool(self.phone.strip() and self.address.strip() and self.postcode.strip())
        if self.role == self.Role.COLLECTOR:
            return details_present and bool(self.service_postcode_list())
        return details_present

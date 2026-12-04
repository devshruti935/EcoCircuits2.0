from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.utils.text import slugify
import re
from .models import SavedAddress, User
from .locations import INDIAN_STATES


def styled_fields(form):
    for field in form.fields.values():
        field.widget.attrs.setdefault("class", "form-control")


class SignupForm(forms.Form):
    name = forms.CharField(max_length=150, label="Name")
    email = forms.EmailField()
    role = forms.ChoiceField(choices=((User.Role.CUSTOMER, "Customer"), (User.Role.COLLECTOR, "Collector")), label="Account type")
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}), help_text="Use at least 8 characters.")
    password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        styled_fields(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean(self):
        cleaned = super().clean()
        password1 = cleaned.get("password1")
        password2 = cleaned.get("password2")
        if password1 and password2 and password1 != password2:
            self.add_error("password2", "The passwords do not match.")
        elif password1:
            candidate = User(first_name=cleaned.get("name", ""), email=cleaned.get("email", ""))
            try:
                password_validation.validate_password(password1, candidate)
            except ValidationError as error:
                self.add_error("password1", error)
        return cleaned

    def save(self, commit=True):
        name = self.cleaned_data["name"].strip()
        base = slugify(name)[:130] or "member"
        username = base
        suffix = 2
        while User.objects.filter(username__iexact=username).exists():
            username = f"{base[:140]}-{suffix}"
            suffix += 1
        user = User(username=username, first_name=name)
        user.email = self.cleaned_data["email"]
        user.role = self.cleaned_data["role"]
        user.is_approved = False
        user.is_active = False
        user.is_staff = user.is_superuser = False
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class EmailOTPForm(forms.Form):
    code = forms.RegexField(
        regex=r"^[0-9]{6}$",
        label="6-digit verification code",
        error_messages={"invalid": "Enter the 6-digit code from your email."},
        widget=forms.TextInput(attrs={
            "autocomplete": "one-time-code", "inputmode": "numeric", "maxlength": "6",
            "pattern": "[0-9]{6}", "placeholder": "Enter your 6-digit code",
        }),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        styled_fields(self)


class ProfileForm(forms.ModelForm):
    city = forms.CharField(label="City", widget=forms.TextInput(attrs={"placeholder": "Enter your city"}))
    state = forms.ChoiceField(label="State / union territory", choices=(('', 'Choose state or union territory'), *INDIAN_STATES))

    class Meta:
        model = User
        fields = ("phone", "address", "city", "state", "postcode", "service_postcodes")
        widgets = {"address": forms.Textarea(attrs={
            "rows": 5,
            "placeholder": "House or flat, street, area/locality, landmark, city, and state",
        })}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.role == User.Role.ADMIN:
            self.fields = {"phone": self.fields["phone"]}
            self.fields["phone"].required = False
        else:
            for field in ("phone", "address", "postcode"):
                self.fields[field].required = True
            for field in ("city", "state"):
                self.fields[field].required = True
            self.fields["address"].help_text = "Type an address and choose a map suggestion, or enter it manually. Include house or flat, street, and locality."
        self.fields["phone"].widget.attrs.update({
            "type": "tel", "inputmode": "numeric", "maxlength": "10",
            "minlength": "10", "pattern": "[0-9]{10}", "placeholder": "10-digit phone number",
        })
        if "postcode" in self.fields:
            self.fields["postcode"].widget.attrs.update({
                "inputmode": "numeric", "maxlength": "6", "minlength": "6",
                "pattern": "[0-9]{6}", "placeholder": "6-digit pincode",
            })
        if self.instance.role != User.Role.COLLECTOR and self.instance.role != User.Role.ADMIN:
            self.fields.pop("service_postcodes")
        elif self.instance.role == User.Role.COLLECTOR:
            self.fields["service_postcodes"].required = True
            self.fields["service_postcodes"].widget = forms.TextInput(attrs={"placeholder": "e.g. 560001, 560002"})
        styled_fields(self)

    def clean_postcode(self):
        postcode = self.cleaned_data.get("postcode", "").strip()
        if postcode and not re.fullmatch(r"[0-9]{6}", postcode):
            raise forms.ValidationError("Enter a 6-digit pincode.")
        return postcode

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "").strip()
        if phone and not re.fullmatch(r"[0-9]{10}", phone):
            raise forms.ValidationError("Enter a 10-digit phone number.")
        return phone

    def clean_service_postcodes(self):
        values = self.cleaned_data.get("service_postcodes", "").split(",")
        codes = list(dict.fromkeys(value.strip().replace(" ", "") for value in values if value.strip()))
        if any(not re.fullmatch(r"[0-9]{6}", code) for code in codes):
            raise forms.ValidationError("Enter each service area as a 6-digit pincode, separated by commas.")
        return ", ".join(codes)


class SavedAddressForm(forms.ModelForm):
    class Meta:
        model = SavedAddress
        fields = ("label", "address", "city", "state", "postcode")
        widgets = {"address": forms.Textarea(attrs={
            "rows": 4,
            "placeholder": "House or flat, street, area/locality, and landmark",
        })}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["label"].widget.attrs["placeholder"] = "e.g. Home, Work"
        self.fields["city"].widget = forms.TextInput(attrs={"placeholder": "Enter your city", "class": "form-control"})
        self.fields["state"].choices = (('', 'Choose state or union territory'), *INDIAN_STATES)
        self.fields["postcode"].widget.attrs.update({
            "inputmode": "numeric", "maxlength": "6", "minlength": "6",
            "pattern": "[0-9]{6}", "placeholder": "6-digit pincode",
        })
        styled_fields(self)

    def clean_postcode(self):
        postcode = self.cleaned_data["postcode"].strip()
        if not re.fullmatch(r"[0-9]{6}", postcode):
            raise forms.ValidationError("Enter a 6-digit pincode.")
        return postcode


class EmailOrUsernameAuthenticationForm(AuthenticationForm):
    def clean(self):
        identity = self.cleaned_data.get("username")
        if identity and "@" in identity:
            user = User.objects.filter(email__iexact=identity.strip()).first()
            if user:
                self.cleaned_data["username"] = user.get_username()
        return super().clean()

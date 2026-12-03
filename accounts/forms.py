from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.utils.text import slugify
from .models import User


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
        user.is_staff = user.is_superuser = False
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("phone", "address", "postcode", "service_postcodes")
        widgets = {"address": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.role == User.Role.ADMIN:
            self.fields = {"phone": self.fields["phone"]}
            self.fields["phone"].required = False
        else:
            for field in ("phone", "address", "postcode"):
                self.fields[field].required = True
        if self.instance.role != User.Role.COLLECTOR and self.instance.role != User.Role.ADMIN:
            self.fields.pop("service_postcodes")
        elif self.instance.role == User.Role.COLLECTOR:
            self.fields["service_postcodes"].required = True
            self.fields["service_postcodes"].widget = forms.TextInput(attrs={"placeholder": "e.g. 560001, 560002"})
        styled_fields(self)

    def clean_postcode(self):
        return self.cleaned_data.get("postcode", "").strip().upper().replace(" ", "")

    def clean_service_postcodes(self):
        values = self.cleaned_data.get("service_postcodes", "").split(",")
        return ", ".join(dict.fromkeys(value.strip().upper().replace(" ", "") for value in values if value.strip()))


class EmailOrUsernameAuthenticationForm(AuthenticationForm):
    def clean(self):
        identity = self.cleaned_data.get("username")
        if identity and "@" in identity:
            user = User.objects.filter(email__iexact=identity.strip()).first()
            if user:
                self.cleaned_data["username"] = user.get_username()
        return super().clean()

from django import forms
from django.utils import timezone
import re
from .models import PickupRequest
from accounts.locations import INDIAN_STATES


class PickupRequestForm(forms.ModelForm):
    city = forms.CharField(label="City", widget=forms.TextInput(attrs={"placeholder": "Enter your city"}))
    state = forms.ChoiceField(label="State / union territory", choices=(('', 'Choose state or union territory'), *INDIAN_STATES))

    class Meta:
        model = PickupRequest
        fields = ("waste_type", "quantity", "estimated_weight_kg", "pickup_address", "city", "state", "postcode", "preferred_datetime", "notes")
        widgets = {
            "pickup_address": forms.Textarea(attrs={
                "rows": 5,
                "placeholder": "House or flat, street, area/locality, landmark, city, and state",
            }),
            "preferred_datetime": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "notes": forms.Textarea(attrs={"rows": 3, "placeholder": "Anything else the collector should know?"}),
        }

    def __init__(self, *args, **kwargs):
        customer = kwargs.pop("customer", None)
        super().__init__(*args, **kwargs)
        self.fields["preferred_datetime"].input_formats = ["%Y-%m-%dT%H:%M"]
        self.fields["pickup_address"].label = "Full pickup address"
        self.fields["pickup_address"].help_text = "Type an address and choose a map suggestion, or enter it manually. Include house or flat, street, and locality."
        self.fields["city"].required = self.fields["state"].required = True
        self.fields["postcode"].widget.attrs.update({
            "inputmode": "numeric", "maxlength": "6", "minlength": "6",
            "pattern": "[0-9]{6}", "placeholder": "6-digit pincode",
        })
        if customer:
            self.fields["pickup_address"].initial = customer.address
            self.fields["city"].initial = customer.city
            self.fields["state"].initial = customer.state
            self.fields["postcode"].initial = customer.postcode
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")

    def clean_postcode(self):
        postcode = self.cleaned_data["postcode"].strip()
        if not re.fullmatch(r"[0-9]{6}", postcode):
            raise forms.ValidationError("Enter a 6-digit pincode.")
        return postcode

    def clean_preferred_datetime(self):
        value = self.cleaned_data["preferred_datetime"]
        if value < timezone.now():
            raise forms.ValidationError("Choose a time in the future.")
        return value

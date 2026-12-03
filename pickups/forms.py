from django import forms
from django.utils import timezone
from .models import PickupRequest


class PickupRequestForm(forms.ModelForm):
    class Meta:
        model = PickupRequest
        fields = ("waste_type", "quantity", "estimated_weight_kg", "pickup_address", "postcode", "preferred_datetime", "notes")
        widgets = {
            "pickup_address": forms.Textarea(attrs={"rows": 2}),
            "preferred_datetime": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "notes": forms.Textarea(attrs={"rows": 3, "placeholder": "Anything else the collector should know?"}),
        }

    def __init__(self, *args, **kwargs):
        customer = kwargs.pop("customer", None)
        super().__init__(*args, **kwargs)
        self.fields["preferred_datetime"].input_formats = ["%Y-%m-%dT%H:%M"]
        if customer:
            self.fields["pickup_address"].initial = customer.address
            self.fields["postcode"].initial = customer.postcode
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")

    def clean_postcode(self):
        return self.cleaned_data["postcode"].strip().upper().replace(" ", "")

    def clean_preferred_datetime(self):
        value = self.cleaned_data["preferred_datetime"]
        if value < timezone.now():
            raise forms.ValidationError("Choose a time in the future.")
        return value

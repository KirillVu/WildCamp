import re

from django import forms
from django.urls import reverse
from django.utils.html import format_html

from .models import Order


class CheckoutForm(forms.ModelForm):
    agree = forms.BooleanField(required=True, label_suffix="", error_messages={"required": "Необходимо согласие на обработку персональных данных."})

    class Meta:
        model = Order
        fields = ("full_name", "phone", "email", "delivery_address", "delivery_method", "payment_method")
        widgets = {"delivery_address": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["agree"].label = format_html(
            'Я согласен(на) на <a href="{}" target="_blank" rel="noopener">обработку персональных данных</a> '
            'и принимаю <a href="{}" target="_blank" rel="noopener">условия оферты</a>',
            reverse("privacy"), reverse("offer"))

    def clean_full_name(self):
        name = " ".join(self.cleaned_data["full_name"].split())
        if len(name) < 3:
            raise forms.ValidationError("Укажите фамилию и имя полностью.")
        return name

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        digits = re.sub(r"\D", "", phone)
        if not re.fullmatch(r"[0-9+()\-\s]+", phone) or not 10 <= len(digits) <= 15:
            raise forms.ValidationError("Введите телефон в формате +7 900 123-45-67.")
        return phone

    def clean_delivery_address(self):
        address = self.cleaned_data["delivery_address"].strip()
        if len(address) < 10:
            raise forms.ValidationError("Укажите адрес доставки полностью: город, улица, дом.")
        return address

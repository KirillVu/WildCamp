from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils.html import format_html


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Электронная почта")
    first_name = forms.CharField(max_length=150, label="Имя")
    agree = forms.BooleanField(required=True, label_suffix="", error_messages={"required": "Необходимо согласие на обработку персональных данных."})

    class Meta:
        model = User
        fields = ("username", "first_name", "email", "password1", "password2")
        labels = {"username": "Логин"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["agree"].label = format_html(
            'Я согласен(на) на <a href="{}" target="_blank" rel="noopener">обработку персональных данных</a>',
            reverse("privacy"))

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с такой почтой уже зарегистрирован.")
        return email


class ProfileForm(forms.ModelForm):
    """Редактирование имени и почты в личном кабинете."""

    email = forms.EmailField(required=True, label="Электронная почта")
    first_name = forms.CharField(max_length=150, label="Имя")

    class Meta:
        model = User
        fields = ("first_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Эта почта уже используется другим пользователем.")
        return email

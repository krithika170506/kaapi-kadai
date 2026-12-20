import re

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Order


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ('full_name', 'phone', 'address', 'city', 'pincode')
        widgets = {'address': forms.Textarea(attrs={'rows': 3})}

    def clean_phone(self):
        phone = re.sub(r'[\s-]', '', self.cleaned_data['phone'])
        if not re.fullmatch(r'(\+91)?[6-9]\d{9}', phone):
            raise forms.ValidationError('Enter a 10-digit Indian mobile number.')
        return phone

    def clean_pincode(self):
        pin = self.cleaned_data['pincode'].strip()
        if not re.fullmatch(r'\d{6}', pin):
            raise forms.ValidationError('Pincode must be 6 digits.')
        return pin

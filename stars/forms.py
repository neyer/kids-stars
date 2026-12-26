from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max

from .models import Kid


class AddKidForm(forms.Form):
    """Adds a kid to one family, optionally with a login.

    The family comes from the view (the logged-in admin's own family), never
    from the submitted data.
    """

    name = forms.CharField(max_length=100)
    username = forms.CharField(max_length=150, required=False)
    password = forms.CharField(widget=forms.PasswordInput, strip=False, required=False)

    def __init__(self, *args, family, **kwargs):
        super().__init__(*args, **kwargs)
        self.family = family

    def clean_name(self):
        name = self.cleaned_data["name"]
        if Kid.objects.filter(family=self.family, name__iexact=name).exists():
            raise ValidationError(f"There's already a kid named {name} in your family.")
        return name

    def clean_username(self):
        username = User.normalize_username(self.cleaned_data["username"])
        if username:
            User._meta.get_field("username").run_validators(username)
            if User.objects.filter(username__iexact=username).exists():
                raise ValidationError("That username is already taken.")
        return username

    def clean(self):
        data = super().clean()
        username, password = data.get("username"), data.get("password")
        if username and not password:
            self.add_error("password", "Choose a password for this login.")
        elif password and not username and "username" not in self.errors:
            self.add_error("username", "Choose a username for this login.")
        elif username and password:
            try:
                validate_password(password, User(username=username))
            except ValidationError as error:
                self.add_error("password", error)
        return data

    def save(self):
        data = self.cleaned_data
        with transaction.atomic():
            user = None
            if data["username"]:
                user = User.objects.create_user(data["username"], password=data["password"])
            last = self.family.kids.aggregate(last=Max("order"))["last"]
            return Kid.objects.create(
                family=self.family,
                name=data["name"],
                user=user,
                order=0 if last is None else last + 1,
            )

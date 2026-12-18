from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from .models import Category, Note


class LoginForm(AuthenticationForm):
    """Bootstrap-styled authentication form with autofill-friendly input attributes."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {
                "class": "form-control",
                "autocomplete": "username",
                "autocorrect": "off",
                "autocapitalize": "none",
                "spellcheck": "false",
                "enterkeyhint": "next",
            }
        )
        self.fields["password"].widget.attrs.update(
            {
                "class": "form-control",
                "autocomplete": "current-password",
                "enterkeyhint": "done",
            }
        )

    def full_clean(self):
        super().full_clean()
        for field_name in self.errors:
            if field_name in self.fields:
                attrs = self.fields[field_name].widget.attrs
                attrs["class"] = f"{attrs.get('class', '')} is-invalid".strip()
                attrs["aria-invalid"] = "true"
                attrs["aria-describedby"] = f"{field_name}-error"


class RegisterForm(UserCreationForm):
    """Bootstrap-styled form for creating a user account."""

    class Meta(UserCreationForm.Meta):
        fields = ("username", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {
                "class": "form-control",
                "autocomplete": "username",
                "autocorrect": "off",
                "autocapitalize": "none",
                "spellcheck": "false",
                "enterkeyhint": "next",
            }
        )
        for field_name in ("password1", "password2"):
            self.fields[field_name].widget.attrs.update(
                {
                    "class": "form-control",
                    "autocomplete": "new-password",
                    "enterkeyhint": "next" if field_name == "password1" else "done",
                }
            )

    def full_clean(self):
        super().full_clean()
        for field_name in self.errors:
            if field_name in self.fields:
                attrs = self.fields[field_name].widget.attrs
                attrs["class"] = f"{attrs.get('class', '')} is-invalid".strip()
                attrs["aria-invalid"] = "true"
                attrs["aria-describedby"] = f"{field_name}-error"


class NoteForm(forms.ModelForm):

    class Meta:
        model = Note
        fields = ["title", "text", "category"]
        widgets = {
            "title": forms.TextInput(
                attrs={"class": "form-control mb-3", "placeholder": "Title"}
            ),
            "text": forms.Textarea(
                attrs={
                    "class": "form-control mb-3",
                    "placeholder": "Write your note...",
                    "rows": 14,
                }
            ),
            "category": forms.Select(attrs={"class": "form-select mb-3"}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Category name",
                    "autocomplete": "off",
                }
            )
        }

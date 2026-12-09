from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import Note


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

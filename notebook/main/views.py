from django.shortcuts import render, get_object_or_404
from django.urls import reverse_lazy
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import CreateView, TemplateView, UpdateView, DeleteView

from .models import Note, Category
from .forms import NoteForm, RegisterForm
from .ai_services import (
    transform_note_text,
    IMPROVE_SYSTEM_PROMPT,
    TRANSLATE_UK_SYSTEM_PROMPT,
    SUMMARIZE_SYSTEM_PROMPT,
    EXTRACT_SKILLS_SYSTEM_PROMPT,
)


class RegisterView(CreateView):
    """Create a user account and send the new user to the sign-in page."""

    form_class = RegisterForm
    template_name = "register.html"
    success_url = reverse_lazy("login")


class NotesView(LoginRequiredMixin, TemplateView):
    """View for displaying notes and categories."""

    template_name = "notes.html"

    def get(self, request):
        notes = Note.objects.filter(user=self.request.user).order_by("-created_at")
        categories = Category.objects.all()
        return render(
            request, self.template_name, {"notes": notes, "categories": categories}
        )


class NotesCreateView(LoginRequiredMixin, CreateView):
    """View for creating and editing notes."""

    model = Note
    template_name = "notes.html"
    form_class = NoteForm
    success_url = reverse_lazy("notes")

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)

    def get_context_data(self):
        context = super().get_context_data()

        context.update(
            {
                "notes": Note.objects.filter(user=self.request.user).order_by(
                    "-created_at"
                ),
                "categories": Category.objects.all(),
                "show_create_form": True,
            }
        )
        return context


class NotesEditView(LoginRequiredMixin, UpdateView):
    """View for creating and editing notes."""

    model = Note
    form_class = NoteForm
    template_name = "notes.html"
    success_url = reverse_lazy("notes")

    def get_context_data(self):
        context = super().get_context_data()
        note = get_object_or_404(Note, pk=self.kwargs["pk"])

        context.update(
            {
                "note": note,
                "notes": Note.objects.filter(user=self.request.user).order_by(
                    "-created_at"
                ),
                "categories": Category.objects.all(),
                "category_id": note.category.id if note.category else None,
                "show_edit_form": True,
                "editing_note": note,
            }
        )
        return context


class NoteDeleteView(LoginRequiredMixin, DeleteView):
    """View for deleting a note."""

    http_method_names = ["post"]
    model = Note
    success_url = reverse_lazy("notes")


class NoteImproveView(LoginRequiredMixin, View):
    """Send note text to the OpenAI API and return the improved text as JSON."""

    def post(self, request):
        return transform_note_text(
            request,
            system_prompt=IMPROVE_SYSTEM_PROMPT,
            empty_error="Please enter some note text to improve.",
            action_label="improve",
        )


class NoteTranslateUkView(LoginRequiredMixin, View):
    """Translate note text to Ukrainian using the configured OpenAI model."""

    def post(self, request):
        return transform_note_text(
            request,
            system_prompt=TRANSLATE_UK_SYSTEM_PROMPT,
            empty_error="Please enter some note text to translate.",
            action_label="translate",
        )


class NoteSummarizeView(LoginRequiredMixin, View):
    """Summarize note text using the configured OpenAI model."""

    def post(self, request):
        return transform_note_text(
            request,
            system_prompt=SUMMARIZE_SYSTEM_PROMPT,
            empty_error="Please enter some note text to summarize.",
            action_label="summarize",
        )


class NoteExtractSkillsView(LoginRequiredMixin, View):
    """Extract technical skills from a job vacancy note using the configured OpenAI model."""

    def post(self, request):
        return transform_note_text(
            request,
            system_prompt=EXTRACT_SKILLS_SYSTEM_PROMPT,
            empty_error="Please enter a job vacancy text to extract technical skills from.",
            action_label="extract skills from",
        )

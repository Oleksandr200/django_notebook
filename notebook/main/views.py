import json

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
from django.urls import reverse_lazy
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import CreateView, TemplateView, UpdateView, DeleteView
from openai import OpenAI, OpenAIError

from .models import Note, Category
from .forms import NoteForm

IMPROVE_SYSTEM_PROMPT = (
    "You are a helpful writing assistant. Improve the clarity, grammar, and "
    "flow of the user's note while preserving its original meaning, tone, and "
    "formatting. Return only the improved note text without extra commentary."
)

TRANSLATE_UK_SYSTEM_PROMPT = (
    "You are a helpful translator. Translate the user's note accurately into "
    "Ukrainian (ISO 639-1 code uk), preserving the original meaning, tone, "
    "and formatting. Return only the translated text without extra commentary."
)

SUMMARIZE_SYSTEM_PROMPT = (
    "You are a helpful writing assistant. Summarize the user's note clearly "
    "and concisely, capturing the key points while preserving the original "
    "meaning and language. Return only the summary without extra commentary."
)

EXTRACT_SKILLS_SYSTEM_PROMPT = (
    "You are a technical recruiter assistant. Extract all technical skills, "
    "technologies, programming languages, frameworks, libraries, tools, "
    "databases, cloud platforms, and technical methodologies mentioned in the "
    "job vacancy text. Return a clean, deduplicated bulleted list of the "
    "extracted technical skills without extra commentary."
)


class NotesView(LoginRequiredMixin, TemplateView):
    """View for displaying notes and categories."""

    template_name = "notes.html"

    def get(self, request):
        notes = Note.objects.all().order_by("-created_at")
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

    def get_context_data(self):
        context = super().get_context_data()

        context.update(
            {
                "notes": Note.objects.all().order_by("-created_at"),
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
                "notes": Note.objects.all().order_by("-created_at"),
                "categories": Category.objects.all(),
                "category_id": note.category.id if note.category else None,
                "show_edit_form": True,
                "editing_note": note,
            }
        )
        return context


class NoteDeleteView(LoginRequiredMixin, DeleteView):
    """View for deleting a note."""

    model = Note
    success_url = reverse_lazy("notes")


def _transform_note_text(request, *, system_prompt, empty_error, action_label):
    """Validate request JSON, call OpenAI chat completions, and return JSON text."""
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON request body."}, status=400)

    text = payload.get("text")
    if not isinstance(text, str) or not text.strip():
        return JsonResponse({"error": empty_error}, status=400)

    if not settings.OPENAI_API_KEY:
        return JsonResponse({"error": "OpenAI API key is not configured."}, status=503)

    client_kwargs = {"api_key": settings.OPENAI_API_KEY}
    if settings.OPENAI_BASE_URL:
        client_kwargs["base_url"] = settings.OPENAI_BASE_URL

    try:
        client = OpenAI(**client_kwargs)
        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text},
            ],
        )
    except OpenAIError as exc:
        return JsonResponse(
            {"error": f"Failed to {action_label} text: {exc}"}, status=502
        )

    result_text = (
        (response.choices[0].message.content or "").strip() if response.choices else ""
    )
    if not result_text:
        return JsonResponse({"error": "OpenAI returned an empty response."}, status=502)

    return JsonResponse({"text": result_text})


class NoteImproveView(LoginRequiredMixin, View):
    """Send note text to the OpenAI API and return the improved text as JSON."""

    def post(self, request):
        return _transform_note_text(
            request,
            system_prompt=IMPROVE_SYSTEM_PROMPT,
            empty_error="Please enter some note text to improve.",
            action_label="improve",
        )


class NoteTranslateUkView(LoginRequiredMixin, View):
    """Translate note text to Ukrainian using the configured OpenAI model."""

    def post(self, request):
        return _transform_note_text(
            request,
            system_prompt=TRANSLATE_UK_SYSTEM_PROMPT,
            empty_error="Please enter some note text to translate.",
            action_label="translate",
        )


class NoteSummarizeView(LoginRequiredMixin, View):
    """Summarize note text using the configured OpenAI model."""

    def post(self, request):
        return _transform_note_text(
            request,
            system_prompt=SUMMARIZE_SYSTEM_PROMPT,
            empty_error="Please enter some note text to summarize.",
            action_label="summarize",
        )


class NoteExtractSkillsView(LoginRequiredMixin, View):
    """Extract technical skills from a job vacancy note using the configured OpenAI model."""

    def post(self, request):
        return _transform_note_text(
            request,
            system_prompt=EXTRACT_SKILLS_SYSTEM_PROMPT,
            empty_error="Please enter a job vacancy text to extract technical skills from.",
            action_label="extract skills from",
        )

import json

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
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


@login_required
def notes(request):
    notes = Note.objects.all().order_by("-created_at")
    categories = Category.objects.all()
    print(f"categories: {categories}")
    return render(request, "notes.html", {"notes": notes, "categories": categories})


@login_required
def note_create(request):
    if request.method == "POST":
        form = NoteForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("notes")
    else:
        form = NoteForm()
    notes = Note.objects.all().order_by("-created_at")
    categories = Category.objects.all()

    return render(
        request,
        "notes.html",
        {
            "form": form,
            "notes": notes,
            "categories": categories,
            "show_create_form": True,
        },
    )


@login_required
def note_edit(request, pk):
    note = get_object_or_404(Note, pk=pk)
    if request.method == "POST":
        form = NoteForm(request.POST, instance=note)
        if form.is_valid():
            form.save()
            print(f"Note updated: {note}")  # Debugging line
    else:
        form = NoteForm(instance=note)
    notes = Note.objects.all().order_by("-created_at")
    categories = Category.objects.all()

    return render(
        request,
        "notes.html",
        {
            "form": form,
            "note": note,
            "notes": notes,
            "categories": categories,
            "category_id": note.category.id if note.category else None,
            "show_edit_form": True,
            "editing_note": note,
        },
    )


@login_required
@require_POST
def note_delete(request, pk):
    note = get_object_or_404(Note, pk=pk)
    note.delete()
    return redirect("notes")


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


@login_required
@require_POST
def note_improve(request):
    """Send note text to the OpenAI API and return the improved text as JSON."""
    return _transform_note_text(
        request,
        system_prompt=IMPROVE_SYSTEM_PROMPT,
        empty_error="Please enter some note text to improve.",
        action_label="improve",
    )


@login_required
@require_POST
def note_translate_uk(request):
    """Translate note text to Ukrainian using the configured OpenAI model."""
    return _transform_note_text(
        request,
        system_prompt=TRANSLATE_UK_SYSTEM_PROMPT,
        empty_error="Please enter some note text to translate.",
        action_label="translate",
    )


@login_required
@require_POST
def note_summarize(request):
    """Summarize note text using the configured OpenAI model."""
    return _transform_note_text(
        request,
        system_prompt=SUMMARIZE_SYSTEM_PROMPT,
        empty_error="Please enter some note text to summarize.",
        action_label="summarize",
    )


@login_required
@require_POST
def note_extract_skills(request):
    """Extract technical skills from a job vacancy note using the configured OpenAI model."""
    return _transform_note_text(
        request,
        system_prompt=EXTRACT_SKILLS_SYSTEM_PROMPT,
        empty_error="Please enter a job vacancy text to extract technical skills from.",
        action_label="extract skills from",
    )

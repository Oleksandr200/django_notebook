import json

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
from openai import OpenAI, OpenAIError

from .models import Note
from .forms import NoteForm

IMPROVE_SYSTEM_PROMPT = (
    "You are a helpful writing assistant. Improve the clarity, grammar, and "
    "flow of the user's note while preserving its original meaning, tone, and "
    "formatting. Return only the improved note text without extra commentary."
)


@login_required
def notes(request):
    notes = Note.objects.all().order_by("-created_at")
    return render(request, "notes.html", {"notes": notes})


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
    return render(
        request, "notes.html", {"form": form, "notes": notes, "show_create_form": True}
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
    return render(
        request,
        "notes.html",
        {
            "form": form,
            "note": note,
            "notes": notes,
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


@login_required
@require_POST
def note_improve(request):
    """Send note text to the OpenAI API and return the improved text as JSON."""
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON request body."}, status=400)

    text = payload.get("text")
    if not isinstance(text, str) or not text.strip():
        return JsonResponse(
            {"error": "Please enter some note text to improve."}, status=400
        )

    if not settings.OPENAI_API_KEY:
        return JsonResponse(
            {"error": "OpenAI API key is not configured."}, status=503
        )

    client_kwargs = {"api_key": settings.OPENAI_API_KEY}
    if settings.OPENAI_BASE_URL:
        client_kwargs["base_url"] = settings.OPENAI_BASE_URL

    try:
        client = OpenAI(**client_kwargs)
        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": IMPROVE_SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
        )
    except OpenAIError as exc:
        return JsonResponse({"error": f"Failed to improve text: {exc}"}, status=502)

    improved_text = (
        (response.choices[0].message.content or "").strip()
        if response.choices
        else ""
    )
    if not improved_text:
        return JsonResponse(
            {"error": "OpenAI returned an empty response."}, status=502
        )

    return JsonResponse({"text": improved_text})

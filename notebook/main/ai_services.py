import json

from django.conf import settings
from django.http import JsonResponse
from openai import OpenAI, OpenAIError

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


def transform_note_text(request, *, system_prompt, empty_error, action_label):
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

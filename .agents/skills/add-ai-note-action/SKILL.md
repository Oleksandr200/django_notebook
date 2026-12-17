---
name: add-ai-note-action
description: >-
  Use this skill when adding a new asynchronous OpenAI text-transformation
  button and endpoint (such as improve, translate, summarize, or extract
  skills) to the Django Notebook editor using transform_note_text.
---

# Add AI Note Text Action

Follow these steps to add a new AI text-transformation button to the note editor (create and edit pages) using the project's shared `transform_note_text` pipeline and Bootstrap 5 UI conventions.

## Steps

1. **Add the prompt in `notebook/main/ai_services.py`**
   - Define a dedicated `<ACTION>_SYSTEM_PROMPT` constant instructing the model to return only the transformed text without extra commentary.
   - Keep request parsing, API-key checks, OpenAI calls, and JSON response handling centralized in `transform_note_text`.

2. **Add the view in `notebook/main/views.py`**
   - Import the prompt and add a `LoginRequiredMixin` + `View` class whose `post()` method delegates to `transform_note_text`:
     ```python
     class Note<Action>View(LoginRequiredMixin, View):
         """<Brief description> using the configured OpenAI model."""
         def post(self, request):
             return transform_note_text(
                 request,
                 system_prompt=<ACTION>_SYSTEM_PROMPT,
                 empty_error="Please enter some note text to <verb>.",
                 action_label="<verb>",
             )
     ```

3. **Register the route in `notebook/main/urls.py`**
   - Import the view class and add a `path('<slug>/', Note<Action>View.as_view(), name='note_<action>')` entry to `urlpatterns`.

4. **Add the Bootstrap 5 button in `notebook/main/templates/note.html`**
   - Place the button inside the AI actions `<div class="d-flex flex-wrap gap-2">` container alongside existing AI buttons:
     ```html
     <button
         type="button"
         id="<action>-btn"
         class="btn btn-outline-secondary rounded-pill"
         data-<action>-url="{% url 'note_<action>' %}"
     >
         <span class="spinner-border spinner-border-sm d-none me-1" aria-hidden="true"></span>
         <span class="<action>-btn-label"><Button Label></span>
     </button>
     ```

5. **Register the button in `notebook/main/static/js/fetch_ai.js`**
   - Add an entry to `aiActionConfigs` so it reuses the shared CSRF-protected `fetch` handler, mutual button disabling, spinner toggle, error alert (`#improve-text-feedback`), and `aria-live` status announcements (`#improve-text-status`):
     ```javascript
     {
         button: document.getElementById("<action>-btn"),
         urlKey: "<camelCaseUrlKey>",
         labelSelector: ".<action>-btn-label",
         idleLabel: "<Button Label>",
         loadingLabel: "<Verb>...",
         emptyError: "Please enter some note text to <verb>.",
         pendingStatus: "<Verbing> note text...",
         doneStatus: "Note text <verbed>.",
         errorStatus: "Failed to <verb> note text.",
         fallbackError: "Failed to <verb> text.",
     },
     ```

6. **Add unit tests in `notebook/main/tests.py`**
   - Add a `TestCase` class mirroring `NoteImproveTests` / `NoteSummarizeTests` covering:
     - Unauthenticated `POST` redirects to `login` with `?next=`.
     - `GET` returns `405`.
     - `note_create` and `note_edit` pages render the button ID, `data-*-url`, and label.
     - Invalid JSON and whitespace-only `text` return `400`.
     - Empty `OPENAI_API_KEY` returns `503`.
     - Mocked `main.ai_services.OpenAI` success returns `200` with `{"text": ...}` using `settings.OPENAI_MODEL` and the expected system prompt.
     - `OpenAIError` returns `502` with `Failed to <verb> text`.

## Validation

Run Django system checks and the `main` app test suite from the repository root. The project uses SQLite for local tests:

```bash
uv run python notebook/manage.py check
uv run python notebook/manage.py test main -v 2
```

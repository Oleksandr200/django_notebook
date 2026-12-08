---
name: add-ai-note-action
description: >-
  Use this skill when adding a new asynchronous OpenAI text-transformation
  button and endpoint (such as improve, translate, or summarize) to the Django
  Notebook editor using _transform_note_text.
---

# Add AI Note Text Action

Follow these steps to add a new AI text-transformation button to the note editor (create and edit pages) using the project's shared `_transform_note_text` pipeline and Bootstrap 5 UI conventions.

## Steps

1. **Add the prompt and view in `notebook/main/views.py`**
   - Define a dedicated `<ACTION>_SYSTEM_PROMPT` constant instructing the model to return only the transformed text without extra commentary.
   - Add a `@login_required` + `@require_POST` view function that delegates to `_transform_note_text`:
     ```python
     @login_required
     @require_POST
     def note_<action>(request):
         """<Brief description> using the configured OpenAI model."""
         return _transform_note_text(
             request,
             system_prompt=<ACTION>_SYSTEM_PROMPT,
             empty_error="Please enter some note text to <verb>.",
             action_label="<verb>",
         )
     ```

2. **Register the route in `notebook/main/urls.py`**
   - Add a `path('<slug>/', views.note_<action>, name='note_<action>')` entry to `urlpatterns`.

3. **Add the Bootstrap 5 button in `notebook/main/templates/note.html`**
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

4. **Register the button in `notebook/main/templates/notes.html`**
   - Add an entry to `aiActionConfigs` inside the editor `<script>` block so it reuses the shared CSRF-protected `fetch` handler, mutual button disabling, spinner toggle, error alert (`#improve-text-feedback`), and `aria-live` status announcements (`#improve-text-status`):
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

5. **Add unit tests in `notebook/main/tests.py`**
   - Add a `TestCase` class mirroring `NoteImproveTests` / `NoteSummarizeTests` covering:
     - Unauthenticated `POST` redirects to `login` with `?next=`.
     - `GET` returns `405`.
     - `note_create` and `note_edit` pages render the button ID, `data-*-url`, and label.
     - Invalid JSON and whitespace-only `text` return `400`.
     - Empty `OPENAI_API_KEY` returns `503`.
     - Mocked `main.views.OpenAI` success returns `200` with `{"text": ...}` using `settings.OPENAI_MODEL` and the expected system prompt.
     - `OpenAIError` returns `502` with `Failed to <verb> text`.

## Validation

Run Django system checks and the `main` app test suite from the repository root:

```bash
uv run python notebook/manage.py check
uv run python notebook/manage.py test main -v 2
```

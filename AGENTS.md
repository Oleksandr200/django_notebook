---
description: Project conventions for Django Notebook templates, Bootstrap 5 UI components, and form/CSRF handling.
---

# Django Notebook Project Guidelines

## Project Structure

```text
django_notebook/
├── notebook/                     # Django project root (run manage.py from here or via uv run python notebook/manage.py)
│   ├── manage.py                 # Django CLI entry point
│   ├── db.sqlite3                # Local SQLite database
│   ├── notebook/                 # Project settings and root URL configuration
│   │   ├── settings.py           # Installed apps, templates, auth redirects, SQLite config
│   │   ├── urls.py               # Root URLs (/admin/ and main.urls)
│   │   ├── asgi.py
│   │   └── wsgi.py
│   └── main/                     # Primary Django app (notes & authentication)
│       ├── models.py             # Note model
│       ├── forms.py              # LoginForm, NoteForm
│       ├── views.py              # Note CRUD views (@login_required)
│       ├── urls.py               # App routes (/login/, /logout/, notes CRUD)
│       ├── admin.py              # NoteAdmin registration
│       ├── tests.py              # Authentication and note deletion tests
│       ├── migrations/           # Database migrations
│       └── templates/
│           ├── login.html        # Sign-in page
│           └── notes.html        # Notes list, editor, and Bootstrap 5 delete modal
├── src/django_notebook/          # Python package entry point
├── pyproject.toml                # Project metadata & dependencies (uv)
├── uv.lock                       # Dependency lock file
├── .python-version               # Python version pin
├── README.md
└── AGENTS.md                     # Project rules and structure
```

## UI & Templates (`django-bootstrap5`)

- This project uses Bootstrap 5 via `django-bootstrap5` (`{% load django_bootstrap5 %}`, `{% bootstrap_css %}`, `{% bootstrap_javascript %}`).
- Use standard Bootstrap 5 components and `data-bs-*` attributes (for example, Bootstrap 5 modals with `data-bs-toggle="modal"`, `data-bs-target`, and `data-bs-dismiss="modal"`) for dialogs, confirmations, and interactive overlays instead of native `<dialog>` elements, custom backdrop CSS, or external CDN polyfills.
- Load `{% bootstrap_javascript %}` in templates that use Bootstrap interactive JS components such as modals.
- Style form widgets and actions with Bootstrap 5 classes (`form-control`, `btn`, `d-flex`, `gap-*`) consistent with existing templates and `forms.py`.

## Forms & Mutating Endpoints

- Keep state-changing actions (such as deleting notes or signing out) as CSRF-protected `POST` forms paired with `@require_POST` views, and avoid nesting `<form>` elements inside other `<form>` elements.

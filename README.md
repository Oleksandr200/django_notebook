# Django Notebook

A simple, Bootstrap-styled note-taking application built with Django 6.1.4. Create, edit, and delete your personal notes with secure user authentication.

**Live deployment (AWS Elastic Beanstalk):** http://django-notebook-env.eba-kupsmktb.eu-north-1.elasticbeanstalk.com

![Python](https://img.shields.io/badge/Python-3.14+-blue.svg)
![Django](https://img.shields.io/badge/Django-6.1.4-green.svg)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5-purple.svg)

## Table of Contents

- [Features](#features)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Usage](#usage)
- [Running Tests](#running-tests)
- [Creating a Superuser](#creating-a-superuser)
- [Environment Configuration](#environment-configuration)
- [Deployment](#deployment)
- [Contributing](#contributing)
- [License](#license)

## Features

- **User authentication** – Sign up, log in, log out (password-protected notes)
- **Create notes** – Add new notes with a title and body text
- **Edit notes** – Update existing notes inline
- **Delete notes** – Remove notes you no longer need
- **Responsive UI** – Built with Bootstrap 5 via `django-bootstrap5`
- **Django Admin** – Manage users and notes through the admin interface
- **SQLite database** – Zero-configuration local database

## Project Structure

```
django-notebook/
├── notebook/
│   ├── manage.py                 # Django CLI entry point
│   ├── db.sqlite3                # Local SQLite database
│   ├── notebook/                 # Project configuration package
│   │   ├── settings.py           # Django settings
│   │   ├── urls.py               # Root URL routing
│   │   ├── wsgi.py               # WSGI application
│   │   └── asgi.py               # ASGI application
│   └── main/                     # Notes application
│       ├── models.py             # Note model
│       ├── views.py              # Views (login, notes, CRUD)
│       ├── urls.py               # App URL routing
│       ├── forms.py              # LoginForm, NoteForm
│       ├── admin.py              # Admin registration
│       ├── apps.py               # App config
│       ├── tests.py              # Authentication tests
│       ├── migrations/           # Database migrations
│       └── templates/
│           ├── login.html        # Sign-in page
│           └── notes.html        # Notes list & editor
├── src/
│   └── django_notebook/
│       └── __init__.py           # Package entry point
├── pyproject.toml                # Project metadata & dependencies
├── uv.lock                       # Dependency lock file
├── .python-version               # Python version pin (3.14)
├── .gitignore                    # Git ignore rules
└── README.md
```

## Prerequisites

- **Python 3.14 or higher** (see `.python-version`)
- **[uv](https://github.com/astral-sh/uv)** – Fast Python package installer and resolver

> This project uses [`uv`](https://docs.astral.sh/uv/) for dependency management instead of `pip`/`venv`.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/your-username/django-notebook.git
cd django-notebook
```

### 2. Install dependencies

Using `uv`:

```bash
uv sync
```

This creates a virtual environment and installs all dependencies listed in `pyproject.toml` (Django 6.1.4, django-bootstrap5 26.4, etc.).

### 3. Apply database migrations

From the `notebook/` directory:

```bash
cd notebook
uv run python manage.py migrate
```

### 4. Create a superuser (for admin access)

```bash
uv run python manage.py createsuperuser
```

Follow the prompts to set a username, email, and password.

## Usage

### Start the development server

From the `notebook/` directory:

```bash
uv run python manage.py runserver
```

The server will start at `http://127.0.0.1:8000/`.

### Available URLs

| Path | Name | Description |
|------|------|-------------|
| `/` | `notes` | View all notes (login required) |
| `/new/` | `note_create` | Create a new note (login required) |
| `/<id>/edit/` | `note_edit` | Edit an existing note (login required) |
| `/<id>/delete/` | `note_delete` | Delete a note (login required) |
| `/login/` | `login` | Sign in |
| `/logout/` | `logout` | Sign out |
| `/admin/` | admin | Django admin (superuser only) |

### Using the `django-notebook` console script

The project defines a console script entry point:

```bash
uv run django-notebook
```

This simply prints `"Hello from django-notebook!"` — it's a package entry point, not a Django server command. To run the Django development server, use `manage.py` as shown above.

## Running Tests

The project includes authentication tests in `notebook/main/tests.py`. Run them with:

```bash
cd notebook
uv run python manage.py test
```

## Creating a Superuser

To access the Django admin (`/admin/`), create a superuser:

```bash
cd notebook
uv run python manage.py createsuperuser
```

Then log in at `http://127.0.0.1:8000/admin/` with your credentials.

## Environment Configuration

Key settings are in `notebook/notebook/settings.py`:

| Setting | Default | Notes |
|---------|---------|-------|
| `DEBUG` | `True` | Set to `False` in production |
| `SECRET_KEY` | `django-insecure-...` | **Change this in production!** |
| `ALLOWED_HOSTS` | `[]` | Add your domain(s) for production |
| `DATABASES` | SQLite (`db.sqlite3`) | Suitable for development; switch to PostgreSQL/MySQL for production |
| `STATIC_URL` | `static/` | Static files URL |

For production, consider:

1. Setting `DEBUG = False`
2. Using a strong, randomly generated `SECRET_KEY`
3. Adding your domain to `ALLOWED_HOSTS`
4. Using a production database (PostgreSQL, MySQL)
5. Serving static files with WhiteNoise or a CDN

## Deployment

### Collect static files

Before deploying to production:

```bash
cd notebook
uv run python manage.py collectstatic
```

### Production server

Use a production WSGI server like Gunicorn:

```bash
uv pip install gunicorn
uv run gunicorn notebook.wsgi:application
```

Or deploy to any platform supporting Python WSGI applications (AWS Elastic Beanstalk, Heroku, Railway, Render, Docker, etc.).

### Live Deployment (AWS)

This project is deployed to AWS Elastic Beanstalk at:

- http://django-notebook-env.eba-kupsmktb.eu-north-1.elasticbeanstalk.com

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m "Add your feature"`
4. Push to the branch: `git push origin feature/your-feature`
5. Open a Pull Request

Please ensure tests pass before submitting a PR.

## License

This project is licensed under the MIT License.

## Author

**Oleksandr200** – [alexselin@live.com](mailto:alexselin@live.com)

---

Built with ❤️ using Django 6.1.4 and Bootstrap 5.
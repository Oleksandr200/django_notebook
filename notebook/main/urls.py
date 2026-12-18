from django.contrib.auth import views as auth_views
from django.urls import path

from .forms import LoginForm
from .views import (
    NoteExtractSkillsView,
    NoteSummarizeView,
    NoteTranslateUkView,
    NotesView,
    NotesCreateView,
    NoteDeleteView,
    NotesEditView,
    NoteImproveView,
    RegisterView,
    CategoryCreateView,
)

urlpatterns = [
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="login.html",
            authentication_form=LoginForm,
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("register/", RegisterView.as_view(), name="register"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", NotesView.as_view(), name="notes"),
    path("new/", NotesCreateView.as_view(), name="note_create"),
    path("categories/new/", CategoryCreateView.as_view(), name="category_create"),
    path("edit/<int:pk>", NotesEditView.as_view(), name="note_edit"),
    path("delete/<int:pk>", NoteDeleteView.as_view(), name="note_delete"),
    path("improve/", NoteImproveView.as_view(), name="note_improve"),
    path("translate-uk/", NoteTranslateUkView.as_view(), name="note_translate_uk"),
    path("summarize/", NoteSummarizeView.as_view(), name="note_summarize"),
    path(
        "extract-skills/", NoteExtractSkillsView.as_view(), name="note_extract_skills"
    ),
]

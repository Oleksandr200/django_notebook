from django.contrib.auth import views as auth_views
from django.urls import path
from . import views
from .forms import LoginForm

urlpatterns = [
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='login.html',
            authentication_form=LoginForm,
            redirect_authenticated_user=True,
        ),
        name='login',
    ),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('', views.notes, name='notes'),
    path('new/', views.note_create, name='note_create'),
    path('improve/', views.note_improve, name='note_improve'),
    path('translate-uk/', views.note_translate_uk, name='note_translate_uk'),
    path('summarize/', views.note_summarize, name='note_summarize'),
    path('extract-skills/', views.note_extract_skills, name='note_extract_skills'),
    path('<int:pk>/edit/', views.note_edit, name='note_edit'),
    path('<int:pk>/delete/', views.note_delete, name='note_delete'),
]
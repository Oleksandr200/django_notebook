import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import TestCase, override_settings
from django.urls import reverse
from openai import OpenAIError

from .models import Category, Note


class AuthenticationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='testuser',
            password='secure-password-123',
        )
        self.note = Note.objects.create(
            user=self.user, title='Test note', text='Some content'
        )

    def test_protected_views_redirect_anonymous_users_to_login(self):
        protected_urls = [
            reverse('notes'),
            reverse('note_create'),
            reverse('note_edit', args=[self.note.pk]),
            reverse('note_delete', args=[self.note.pk]),
        ]
        login_url = reverse('login')
        for url in protected_urls:
            response = self.client.get(url)
            self.assertRedirects(response, f'{login_url}?next={url}')

    def test_login_page_renders_with_autofill_attributes(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'autocomplete="username"')
        self.assertContains(response, 'autocomplete="current-password"')
        self.assertContains(response, 'Sign in')
        self.assertContains(response, reverse('register'))

    def test_register_page_renders_with_autofill_attributes(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'autocomplete="username"')
        self.assertContains(response, 'autocomplete="new-password"')
        self.assertContains(response, 'Create account')

    def test_register_creates_user_and_redirects_to_login(self):
        response = self.client.post(
            reverse('register'),
            {
                'username': 'newuser',
                'password1': 'secure-password-123',
                'password2': 'secure-password-123',
            },
        )
        self.assertRedirects(response, reverse('login'))
        self.assertTrue(
            get_user_model().objects.filter(username='newuser').exists()
        )
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_register_rejects_existing_username(self):
        response = self.client.post(
            reverse('register'),
            {
                'username': 'testuser',
                'password1': 'another-password-123',
                'password2': 'another-password-123',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'A user with that username already exists.')
        self.assertEqual(
            get_user_model().objects.filter(username='testuser').count(), 1
        )

    def test_register_invalid_password_confirmation_shows_error(self):
        response = self.client.post(
            reverse('register'),
            {
                'username': 'newuser',
                'password1': 'secure-password-123',
                'password2': 'different-password-123',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'password fields')
        self.assertFalse(
            get_user_model().objects.filter(username='newuser').exists()
        )

    def test_login_success_redirects_to_notes(self):
        response = self.client.post(
            reverse('login'),
            {'username': 'testuser', 'password': 'secure-password-123'},
        )
        self.assertRedirects(response, reverse('notes'))
        self.assertTrue(int(self.client.session['_auth_user_id']) == self.user.pk)

    def test_login_respects_next_parameter(self):
        next_url = reverse('note_create')
        response = self.client.post(
            reverse('login'),
            {
                'username': 'testuser',
                'password': 'secure-password-123',
                'next': next_url,
            },
        )
        self.assertRedirects(response, next_url)

    def test_login_invalid_credentials_shows_error(self):
        response = self.client.post(
            reverse('login'),
            {'username': 'testuser', 'password': 'wrong-password'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'Please enter a correct username and password.',
        )
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_authenticated_user_redirected_away_from_login(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('login'))
        self.assertRedirects(response, reverse('notes'))

    def test_logout_logs_user_out_and_redirects_to_login(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('login'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_authenticated_user_can_view_notes_and_sign_out_button(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('notes'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Signed in as')
        self.assertContains(response, 'testuser')
        self.assertContains(response, 'Sign out')


class NoteDeleteTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='testuser',
            password='secure-password-123',
        )
        self.client.force_login(self.user)
        self.note = Note.objects.create(
            user=self.user, title='Note to delete', text='Body'
        )

    def test_category_modal_is_rendered(self):
        response = self.client.get(reverse('notes'))
        self.assertContains(response, '+ New Category')
        self.assertContains(response, 'id="new-category-modal"')
        self.assertContains(response, f'action="{reverse("category_create")}"')

    def test_authenticated_user_can_create_category(self):
        response = self.client.post(
            reverse('category_create'), {'name': 'Work'}
        )
        self.assertRedirects(response, reverse('notes'))
        category = Category.objects.get(name='Work')
        self.assertEqual(category.user, self.user)

    def test_different_users_can_create_categories_with_same_name(self):
        other_user = get_user_model().objects.create_user(
            username='otheruser', password='secure-password-123'
        )
        Category.objects.create(user=self.user, name='Shared')
        self.client.force_login(other_user)

        response = self.client.post(
            reverse('category_create'), {'name': 'Shared'}
        )

        self.assertRedirects(response, reverse('notes'))
        self.assertEqual(Category.objects.filter(name='Shared').count(), 2)

    def test_category_creation_requires_authentication(self):
        self.client.logout()
        response = self.client.post(
            reverse('category_create'), {'name': 'Private'}
        )
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('category_create')}",
        )

    def test_authenticated_user_can_create_note(self):
        response = self.client.post(
            reverse('note_create'),
            {'title': 'Created note', 'text': 'Created content', 'category': ''},
        )

        self.assertRedirects(response, reverse('notes'))
        note = Note.objects.get(title='Created note')
        self.assertEqual(note.user, self.user)
        self.assertEqual(note.text, 'Created content')

    def test_create_page_does_not_show_delete_button(self):
        response = self.client.get(reverse('note_create'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'delete-note-modal')

    def test_edit_page_renders_delete_modal_and_form(self):
        response = self.client.get(reverse('note_edit', args=[self.note.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-bs-toggle="modal"')
        self.assertContains(response, 'data-bs-target="#delete-note-modal"')
        self.assertContains(response, 'id="delete-note-modal"')
        self.assertContains(response, f'action="{reverse("note_delete", args=[self.note.pk])}"')

    def test_delete_get_is_not_allowed(self):
        response = self.client.get(reverse('note_delete', args=[self.note.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertTrue(Note.objects.filter(pk=self.note.pk).exists())

    def test_delete_post_removes_note_and_redirects(self):
        response = self.client.post(reverse('note_delete', args=[self.note.pk]))
        self.assertRedirects(response, reverse('notes'))
        self.assertFalse(Note.objects.filter(pk=self.note.pk).exists())

    def test_delete_missing_note_returns_404(self):
        response = self.client.post(reverse('note_delete', args=[99999]))
        self.assertEqual(response.status_code, 404)


class NoteImproveTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='testuser',
            password='secure-password-123',
        )
        self.note = Note.objects.create(user=self.user, title='Draft', text='raw note text')
        self.url = reverse('note_improve')

    def test_improve_requires_authentication(self):
        response = self.client.post(
            self.url,
            data=json.dumps({'text': 'hello'}),
            content_type='application/json',
        )
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_improve_get_is_not_allowed(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 405)

    def test_improve_button_rendered_on_create_and_edit_pages(self):
        self.client.force_login(self.user)
        for page_url in [reverse('note_create'), reverse('note_edit', args=[self.note.pk])]:
            response = self.client.get(page_url)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'id="improve-text-btn"')
            self.assertContains(response, f'data-improve-url="{self.url}"')

    def test_improve_invalid_json_returns_400(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data='not-json',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    def test_improve_empty_text_returns_400(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': '   '}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    @override_settings(OPENAI_API_KEY='')
    def test_improve_missing_api_key_returns_503(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': 'Some rough text'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 503)

    @override_settings(OPENAI_API_KEY='test-key', OPENAI_MODEL='gpt-test', OPENAI_BASE_URL='')
    @patch('main.ai_services.OpenAI')
    def test_improve_success_returns_improved_text(self, mock_openai_cls):
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='Improved note text.'))]
        )
        mock_openai_cls.return_value = mock_client

        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': 'raw note text'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'text': 'Improved note text.'})
        mock_openai_cls.assert_called_once_with(api_key='test-key')
        mock_client.chat.completions.create.assert_called_once()
        _, kwargs = mock_client.chat.completions.create.call_args
        self.assertEqual(kwargs['model'], 'gpt-test')
        self.assertEqual(kwargs['messages'][-1], {'role': 'user', 'content': 'raw note text'})

    @override_settings(OPENAI_API_KEY='test-key', OPENAI_MODEL='gpt-test', OPENAI_BASE_URL='')
    @patch('main.ai_services.OpenAI')
    def test_improve_openai_error_returns_502(self, mock_openai_cls):
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = OpenAIError('API failure')
        mock_openai_cls.return_value = mock_client

        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': 'raw note text'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 502)
        self.assertIn('Failed to improve text', response.json()['error'])


class NoteTranslateUkTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='testuser',
            password='secure-password-123',
        )
        self.note = Note.objects.create(user=self.user, title='Draft', text='Hello world')
        self.url = reverse('note_translate_uk')

    def test_translate_requires_authentication(self):
        response = self.client.post(
            self.url,
            data=json.dumps({'text': 'Hello'}),
            content_type='application/json',
        )
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_translate_get_is_not_allowed(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 405)

    def test_translate_button_rendered_on_create_and_edit_pages(self):
        self.client.force_login(self.user)
        for page_url in [reverse('note_create'), reverse('note_edit', args=[self.note.pk])]:
            response = self.client.get(page_url)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'id="translate-uk-btn"')
            self.assertContains(response, f'data-translate-url="{self.url}"')
            self.assertContains(response, 'Translate to Ukrainian')

    def test_translate_invalid_json_returns_400(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data='not-json',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    def test_translate_empty_text_returns_400(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': '   '}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    @override_settings(OPENAI_API_KEY='')
    def test_translate_missing_api_key_returns_503(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': 'Hello world'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 503)

    @override_settings(OPENAI_API_KEY='test-key', OPENAI_MODEL='gpt-test', OPENAI_BASE_URL='')
    @patch('main.ai_services.OpenAI')
    def test_translate_success_returns_ukrainian_text(self, mock_openai_cls):
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='Привіт, світе'))]
        )
        mock_openai_cls.return_value = mock_client

        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': 'Hello world'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'text': 'Привіт, світе'})
        mock_openai_cls.assert_called_once_with(api_key='test-key')
        mock_client.chat.completions.create.assert_called_once()
        _, kwargs = mock_client.chat.completions.create.call_args
        self.assertEqual(kwargs['model'], 'gpt-test')
        self.assertIn('Ukrainian', kwargs['messages'][0]['content'])
        self.assertEqual(kwargs['messages'][-1], {'role': 'user', 'content': 'Hello world'})

    @override_settings(OPENAI_API_KEY='test-key', OPENAI_MODEL='gpt-test', OPENAI_BASE_URL='')
    @patch('main.ai_services.OpenAI')
    def test_translate_openai_error_returns_502(self, mock_openai_cls):
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = OpenAIError('API failure')
        mock_openai_cls.return_value = mock_client

        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': 'Hello world'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 502)
        self.assertIn('Failed to translate text', response.json()['error'])


class NoteSummarizeTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='testuser',
            password='secure-password-123',
        )
        self.note = Note.objects.create(
            user=self.user, title='Long note', text='Long detailed note text'
        )
        self.url = reverse('note_summarize')

    def test_summarize_requires_authentication(self):
        response = self.client.post(
            self.url,
            data=json.dumps({'text': 'Long detailed note text'}),
            content_type='application/json',
        )
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_summarize_get_is_not_allowed(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 405)

    def test_summarize_button_rendered_on_create_and_edit_pages(self):
        self.client.force_login(self.user)
        for page_url in [reverse('note_create'), reverse('note_edit', args=[self.note.pk])]:
            response = self.client.get(page_url)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'id="summarize-text-btn"')
            self.assertContains(response, f'data-summarize-url="{self.url}"')
            self.assertContains(response, 'Summarize text')

    def test_summarize_invalid_json_returns_400(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data='not-json',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    def test_summarize_empty_text_returns_400(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': '   '}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    @override_settings(OPENAI_API_KEY='')
    def test_summarize_missing_api_key_returns_503(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': 'Long detailed note text'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 503)

    @override_settings(OPENAI_API_KEY='test-key', OPENAI_MODEL='gpt-test', OPENAI_BASE_URL='')
    @patch('main.ai_services.OpenAI')
    def test_summarize_success_returns_summary_text(self, mock_openai_cls):
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='Short summary.'))]
        )
        mock_openai_cls.return_value = mock_client

        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': 'Long detailed note text'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'text': 'Short summary.'})
        mock_openai_cls.assert_called_once_with(api_key='test-key')
        mock_client.chat.completions.create.assert_called_once()
        _, kwargs = mock_client.chat.completions.create.call_args
        self.assertEqual(kwargs['model'], 'gpt-test')
        self.assertIn('Summarize', kwargs['messages'][0]['content'])
        self.assertEqual(
            kwargs['messages'][-1],
            {'role': 'user', 'content': 'Long detailed note text'},
        )

    @override_settings(OPENAI_API_KEY='test-key', OPENAI_MODEL='gpt-test', OPENAI_BASE_URL='')
    @patch('main.ai_services.OpenAI')
    def test_summarize_openai_error_returns_502(self, mock_openai_cls):
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = OpenAIError('API failure')
        mock_openai_cls.return_value = mock_client

        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': 'Long detailed note text'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 502)
        self.assertIn('Failed to summarize text', response.json()['error'])


class NoteExtractSkillsTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='testuser',
            password='secure-password-123',
        )
        self.note = Note.objects.create(
            user=self.user,
            title='Backend Vacancy',
            text='Looking for Python, Django, PostgreSQL, and Docker experience.',
        )
        self.url = reverse('note_extract_skills')

    def test_extract_skills_requires_authentication(self):
        response = self.client.post(
            self.url,
            data=json.dumps({'text': self.note.text}),
            content_type='application/json',
        )
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_extract_skills_get_is_not_allowed(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 405)

    def test_extract_skills_button_rendered_on_create_and_edit_pages(self):
        self.client.force_login(self.user)
        for page_url in [reverse('note_create'), reverse('note_edit', args=[self.note.pk])]:
            response = self.client.get(page_url)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'id="extract-skills-btn"')
            self.assertContains(response, f'data-extract-skills-url="{self.url}"')
            self.assertContains(response, 'Extract technical skills')

    def test_extract_skills_invalid_json_returns_400(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data='not-json',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    def test_extract_skills_empty_text_returns_400(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': '   '}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    @override_settings(OPENAI_API_KEY='')
    def test_extract_skills_missing_api_key_returns_503(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': self.note.text}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 503)

    @override_settings(OPENAI_API_KEY='test-key', OPENAI_MODEL='gpt-test', OPENAI_BASE_URL='')
    @patch('main.ai_services.OpenAI')
    def test_extract_skills_success_returns_extracted_skills(self, mock_openai_cls):
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content='- Python\n- Django\n- PostgreSQL\n- Docker')
                )
            ]
        )
        mock_openai_cls.return_value = mock_client

        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': self.note.text}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {'text': '- Python\n- Django\n- PostgreSQL\n- Docker'},
        )
        mock_openai_cls.assert_called_once_with(api_key='test-key')
        mock_client.chat.completions.create.assert_called_once()
        _, kwargs = mock_client.chat.completions.create.call_args
        self.assertEqual(kwargs['model'], 'gpt-test')
        self.assertIn('technical skills', kwargs['messages'][0]['content'])
        self.assertEqual(
            kwargs['messages'][-1],
            {'role': 'user', 'content': self.note.text},
        )

    @override_settings(OPENAI_API_KEY='test-key', OPENAI_MODEL='gpt-test', OPENAI_BASE_URL='')
    @patch('main.ai_services.OpenAI')
    def test_extract_skills_openai_error_returns_502(self, mock_openai_cls):
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = OpenAIError('API failure')
        mock_openai_cls.return_value = mock_client

        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({'text': self.note.text}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 502)
        self.assertIn('Failed to extract skills from text', response.json()['error'])


class StaticFetchAiScriptTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='testuser',
            password='secure-password-123',
        )
        self.note = Note.objects.create(user=self.user, title='Test', text='Body')

    def test_editor_pages_include_static_fetch_ai_script_and_textarea_id(self):
        self.client.force_login(self.user)
        for page_url in [reverse('note_create'), reverse('note_edit', args=[self.note.pk])]:
            response = self.client.get(page_url)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'src="/static/js/fetch_ai.js"')
            self.assertContains(response, 'data-textarea-id="id_text"')

    def test_fetch_ai_js_contains_no_django_template_tags(self):
        script_path = finders.find('js/fetch_ai.js')
        self.assertIsNotNone(script_path)
        content = Path(script_path).read_text(encoding='utf-8')
        self.assertNotIn('{{', content)
        self.assertNotIn('{%', content)

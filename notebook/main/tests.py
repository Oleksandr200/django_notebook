import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from openai import OpenAIError

from .models import Note


class AuthenticationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='testuser',
            password='secure-password-123',
        )
        self.note = Note.objects.create(title='Test note', text='Some content')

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
        self.note = Note.objects.create(title='Note to delete', text='Body')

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
        self.note = Note.objects.create(title='Draft', text='raw note text')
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
    @patch('main.views.OpenAI')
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
    @patch('main.views.OpenAI')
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

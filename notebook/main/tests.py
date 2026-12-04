from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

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

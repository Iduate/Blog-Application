from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from unittest.mock import patch
from .models import Post, Profile

class DeepidvKycTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='password123', email='test@example.com')
        # Profile is created automatically by the signal

    def test_profile_created_by_signal(self):
        self.assertTrue(hasattr(self.user, 'profile'))
        self.assertFalse(self.user.profile.deepidv_verified)
        self.assertEqual(self.user.profile.deepidv_status, 'unverified')

    def test_deepidv_verify_view_requires_login(self):
        response = self.client.get(reverse('deepidv-verify'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_deepidv_verify_view_authenticated(self):
        self.client.login(username='testuser', password='password123')
        response = self.client.get(reverse('deepidv-verify'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'blog/deepidv_verify.html')

    @patch('requests.post')
    @patch.dict('os.environ', {'deepidv_api_key': 'test_api_key_123', 'deepidv_workflow_id': 'test_workflow'})
    def test_deepidv_start_verification_success(self, mock_post):
        mock_response = mock_post.return_return = mock_post
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            'id': 'session_abc_123',
            'status': 'pending',
            'url': 'https://verify.deepidv.com/start/abc123_url'
        }

        self.client.login(username='testuser', password='password123')
        response = self.client.post(reverse('deepidv-verify'))

        # Verify redirect to deepidv url
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, 'https://verify.deepidv.com/start/abc123_url')

        # Check database updates
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.deepidv_session_id, 'session_abc_123')
        self.assertEqual(self.user.profile.deepidv_status, 'pending')
        self.assertEqual(self.user.profile.deepidv_url, 'https://verify.deepidv.com/start/abc123_url')
        self.assertFalse(self.user.profile.deepidv_verified)

    @patch('requests.post')
    @patch.dict('os.environ', {})
    def test_deepidv_start_verification_missing_api_key(self, mock_post):
        self.client.login(username='testuser', password='password123')
        response = self.client.post(reverse('deepidv-verify'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('deepidv-verify'))
        mock_post.assert_not_called()

    @patch('requests.get')
    @patch.dict('os.environ', {'deepidv_api_key': 'test_api_key_123'})
    def test_deepidv_check_status_verified(self, mock_get):
        profile = self.user.profile
        profile.deepidv_session_id = 'session_abc_123'
        profile.save()

        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            'id': 'session_abc_123',
            'status': 'verified'
        }

        self.client.login(username='testuser', password='password123')
        response = self.client.post(reverse('deepidv-status'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('deepidv-verify'))

        profile.refresh_from_db()
        self.assertEqual(profile.deepidv_status, 'verified')
        self.assertTrue(profile.deepidv_verified)

    def test_create_post_requires_deepidv_verification(self):
        self.client.login(username='testuser', password='password123')
        # Try to access create post view when unverified
        response = self.client.get(reverse('post-create'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('deepidv-verify'))

        # Now mark the user as verified
        profile = self.user.profile
        profile.deepidv_verified = True
        profile.save()

        response = self.client.get(reverse('post-create'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'blog/post_form.html')


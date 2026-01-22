from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from unittest.mock import patch

User = get_user_model()


class UploadImageViewTests(TestCase):
    def setUp(self):
        self.username = "bob"
        self.password = "pass"
        self.user = User.objects.create_user(self.username, 'bob@example.com', self.password)
        self.client = Client()
        logged_in = self.client.login(username=self.username, password=self.password)
        # sanity: ensure login succeeded
        self.assertTrue(logged_in)

    @patch('filestorage.utils.save_image_with_thumbnail')
    def test_upload_image_returns_urls(self, mock_save):
        mock_save.return_value = {'url': '/media/listings/orig.jpg', 'thumbnail_url': '/media/listings/thumb.jpg'}
        img = SimpleUploadedFile('test.jpg', b'\xff\xd8\xff\xdb\x00\x43', content_type='image/jpeg')
        resp = self.client.post(reverse('listings:upload_image'), {'file': img})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data.get('status'), 'ok')
        self.assertEqual(data.get('url'), '/media/listings/orig.jpg')
        self.assertEqual(data.get('thumbnail_url'), '/media/listings/thumb.jpg')

    def test_upload_image_no_file_returns_400(self):
        resp = self.client.post(reverse('listings:upload_image'), {})
        self.assertEqual(resp.status_code, 400)

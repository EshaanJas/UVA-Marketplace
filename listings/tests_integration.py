from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse

from .models import Listing

User = get_user_model()


class ListingsIntegrationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('integ', 'i@example.com', 'pass')
        self.client = Client()
        self.client.login(username='integ', password='pass')

    def test_create_and_view_listing_flow(self):
        # create listing via form
        resp = self.client.post(reverse('listings:create'), {
            'title': 'Integration Item',
            'description': 'Integration test',
            'price': '9.99',
            'condition': 'New',
            'is_public': 'on'
        }, follow=True)
        self.assertEqual(resp.status_code, 200)
        # should redirect to detail page where the title appears
        self.assertContains(resp, 'Integration Item')

        # browse index
        resp2 = self.client.get(reverse('listings:index'))
        self.assertEqual(resp2.status_code, 200)
        self.assertContains(resp2, 'Integration Item')
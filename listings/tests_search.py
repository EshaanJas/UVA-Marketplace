from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from .models import Listing

User = get_user_model()

class ListingsSearchFilterTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='u1', password='pass')
        Listing.objects.create(
            title='Calculus Textbook',
            description='Math book',
            price=10.00,
            category='Books',
            condition='Good',
            seller=self.user
        )
        Listing.objects.create(
            title='Wooden Desk',
            description='Furniture',
            price=50.00,
            category='Furniture',
            condition='Used',
            seller=self.user
        )
        Listing.objects.create(
            title='Laptop for sale',
            description='Electronics',
            price=300.00,
            category='Electronics',
            condition='Like New',
            seller=self.user
        )

    def test_search_matches_title_and_description(self):
        resp = self.client.get(reverse('listings:index') + '?q=Calculus')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Calculus Textbook')
        self.assertNotContains(resp, 'Wooden Desk')

        resp = self.client.get(reverse('listings:index') + '?q=Furniture')
        self.assertContains(resp, 'Wooden Desk')
        self.assertNotContains(resp, 'Calculus Textbook')

    def test_category_filter(self):
        resp = self.client.get(reverse('listings:index') + '?category=Books')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Calculus Textbook')
        self.assertNotContains(resp, 'Laptop for sale')

    def test_search_and_category_combined(self):
        resp = self.client.get(reverse('listings:index') + '?q=Laptop&category=Electronics')
        self.assertContains(resp, 'Laptop for sale')
        self.assertNotContains(resp, 'Calculus Textbook')
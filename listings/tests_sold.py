from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from .models import Listing

User = get_user_model()

class ListingsSoldStatusTests(TestCase):
    def setUp(self):
        self.seller = User.objects.create_user(username='seller', password='pass')
        self.other = User.objects.create_user(username='other', password='pass')
        self.listing = Listing.objects.create(
            title='Chair',
            description='Comfortable chair',
            price=20.00,
            category='Furniture',
            condition='Good',
            seller=self.seller
        )

    def test_seller_can_mark_sold(self):
        self.client.login(username='seller', password='pass')
        resp = self.client.post(reverse('listings:mark_sold', args=[self.listing.pk]))
        self.assertEqual(resp.status_code, 302)
        self.listing.refresh_from_db()
        self.assertTrue(self.listing.is_sold)
        self.assertIsNotNone(self.listing.sold_at)

    def test_other_cannot_mark_sold(self):
        self.client.login(username='other', password='pass')
        resp = self.client.post(reverse('listings:mark_sold', args=[self.listing.pk]))
        self.assertEqual(resp.status_code, 400)
        self.listing.refresh_from_db()
        self.assertFalse(self.listing.is_sold)
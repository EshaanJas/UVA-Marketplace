from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse

from .models import Listing, ListingImage

User = get_user_model()


class ListingModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='alice', email='alice@example.com', password='pass')

    def test_create_listing_and_repr(self):
        listing = Listing.objects.create(
            seller=self.user,
            title="Vintage Lamp",
            description="Nice lamp",
            price="25.00",
            condition="Good",
        )
        # __str__ should return title
        self.assertEqual(str(listing), "Vintage Lamp")

        # No images yet
        self.assertIsNone(listing.primary_image())
        self.assertEqual(listing.image_info(), [])


class UploadAndAttachTests(TestCase):
    def setUp(self):
        self.username = "bob"
        self.password = "pass"
        self.user = User.objects.create_user(self.username, 'bob@example.com', self.password)
        self.client = Client()
        self.assertTrue(self.client.login(username=self.username, password=self.password))

    def test_attach_image_to_listing(self):
        listing = Listing.objects.create(
            seller=self.user,
            title="Test Item",
            description="Testing attach",
            price="1.00",
            condition="New",
        )

        resp = self.client.post(reverse('listings:attach_image'), {
            'listing_id': listing.pk,
            'url': 'https://example.com/orig.jpg',
            'thumbnail_url': 'https://example.com/thumb.jpg',
            'alt': 'Example image'
        })

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data.get('status'), 'ok')
        self.assertIn('id', data)
        self.assertEqual(data.get('url'), 'https://example.com/orig.jpg')
        self.assertEqual(data.get('thumbnail_url'), 'https://example.com/thumb.jpg')

        # ensure ListingImage was created and linked
        img = ListingImage.objects.get(pk=data.get('id'))
        self.assertEqual(img.listing, listing)
        self.assertEqual(img.external_url, 'https://example.com/orig.jpg')
        self.assertEqual(img.external_thumbnail_url, 'https://example.com/thumb.jpg')

    def test_attach_image_missing_params(self):
        resp = self.client.post(reverse('listings:attach_image'), {
            'listing_id': '',
            'url': ''
        })
        self.assertEqual(resp.status_code, 400)
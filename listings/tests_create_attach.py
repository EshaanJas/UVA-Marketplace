from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from .models import Listing, ListingImage

User = get_user_model()

class CreateListingAttachTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='seller', password='pass')
        self.client.login(username='seller', password='pass')

    def test_create_listing_with_image_urls_attaches_images(self):
        resp = self.client.post(reverse('listings:create'), {
            'title': 'With Images',
            'description': 'Has images',
            'price': '12.00',
            'condition': 'Good',
            'is_public': 'on',
            'image_urls': ['https://example.com/img1.jpg', 'https://example.com/img2.jpg'],
            'thumbnail_urls': ['https://example.com/t1.jpg', 'https://example.com/t2.jpg'],
        })
        # listing created and redirects
        self.assertEqual(Listing.objects.count(), 1)
        listing = Listing.objects.first()
        images = ListingImage.objects.filter(listing=listing).order_by('order')
        self.assertEqual(images.count(), 2)
        self.assertEqual(images[0].external_url, 'https://example.com/img1.jpg')
        self.assertEqual(images[0].external_thumbnail_url, 'https://example.com/t1.jpg')
from django.db import models
from django.conf import settings
from django.urls import reverse


class Listing(models.Model):
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='listings', null=True, blank=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    category = models.CharField(max_length=50, default='Unspecified', blank=True)
    condition = models.CharField(max_length=50, default='Used')
    is_public = models.BooleanField(default=True)
    # sold status: seller can mark a listing as sold; optional timestamp when marked
    is_sold = models.BooleanField(default=False)
    sold_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('listings:detail', args=[self.pk])

    def primary_image(self):
        img = self.images.order_by('order').first()
        return img

    def image_info(self):
        out = []
        seen = set()
        # iterate in defined ordering but skip duplicates by PK
        for img in self.images.all().order_by('order', 'created_at'):
            if img.pk in seen:
                continue
            seen.add(img.pk)
            url = img.url
            thumb = img.thumbnail_url
            out.append({
                'url': url,
                'thumbnail_url': thumb,
                'alt': img.alt_text or self.title,
            })
        return out


class ListingImage(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='listings/', null=True, blank=True)
    external_url = models.URLField(blank=True)
    external_thumbnail_url = models.URLField(blank=True)
    alt_text = models.CharField(max_length=200, blank=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"{self.listing.title} - image {self.pk}"

    @property
    def url(self):
        if self.external_url:
            return self.external_url
        try:
            return self.image.url
        except Exception:
            return ''

    @property
    def thumbnail_url(self):
        if self.external_thumbnail_url:
            return self.external_thumbnail_url
        return self.url
from django.db import models
#Source: https://docs.djangoproject.com/en/5.2/ref/contrib/messages/
# Create your models here.
from django.contrib.auth.models import User

class Message(models.Model):
    sending_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    receiving_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    listing = models.ForeignKey('listings.Listing', null=True, blank=True, on_delete=models.SET_NULL, related_name='messages')
    subject = models.CharField(max_length=255, blank=True)
    body = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['-timestamp']


    def __str__(self):
        if self.listing:
            return f'Message from {self.sending_user} to {self.receiving_user} about listing {self.listing.id}'
        return f'Message from {self.sending_user} to {self.receiving_user}'

from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('messaging', '0001_initial'),
        ('listings', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='message',
            name='listing',
            field=models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name='messages', to='listings.Listing'),
        ),
    ]
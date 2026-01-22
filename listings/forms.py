from django import forms
from .models import Listing

CONDITION_CHOICES = [
    ('New', 'New'),
    ('Like New', 'Like New'),
    ('Good', 'Good'),
    ('Used', 'Used'),
    ('For parts', 'For parts'),
]

CATEGORY_CHOICES = [
    ('', 'Select a category'),
    ('Books', 'Books'),
    ('Furniture', 'Furniture'),
    ('Electronics', 'Electronics'),
    ('Clothing', 'Clothing'),
    ('Other', 'Other'),
]

class ListingForm(forms.ModelForm):
    # explicit ChoiceFields so the template Select has options and preselected values
    condition = forms.ChoiceField(
        choices=CONDITION_CHOICES,
        widget=forms.Select(attrs={'class': 'w-full border rounded-md px-3 py-2'})
    )
    category = forms.ChoiceField(
        choices=CATEGORY_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'w-full border rounded-md px-3 py-2'})
    )

    class Meta:
        model = Listing
        fields = ['title', 'description', 'price', 'category', 'condition', 'is_public']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'w-full border rounded-md px-3 py-2',
                'placeholder': 'Short descriptive title'
            }),
            'description': forms.Textarea(attrs={
                'rows': 4,
                'class': 'w-full border rounded-md px-3 py-2 h-32'
            }),
            'price': forms.NumberInput(attrs={
                'step': '0.01',
                'class': 'w-40 border rounded-md px-3 py-2'
            }),
            'is_public': forms.CheckboxInput(attrs={
                'class': ''
            }),
        }
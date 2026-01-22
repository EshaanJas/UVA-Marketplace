from django import forms
from .models import UserProfile


class ProfileEditForm(forms.ModelForm):
    sustainability_interests = forms.MultipleChoiceField(
        choices=UserProfile.SUSTAINABILITY_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={
            'class': 'space-y-2'
        }),
        label='Sustainability Interests',
        help_text='Select all that apply to you.'
    )
    
    class Meta:
        model = UserProfile
        fields = ['nickname', 'bio', 'sustainability_interests']
        widgets = {
            'nickname': forms.TextInput(attrs={
                'class': 'block w-full rounded-md border-gray-300 shadow-sm focus:border-primary focus:ring-primary',
                'placeholder': 'Enter a nickname or handle (optional)',
                'maxlength': '50',
            }),
            'bio': forms.Textarea(attrs={
                'class': 'block w-full rounded-md border-gray-300 shadow-sm focus:border-primary focus:ring-primary',
                'placeholder': 'Tell others about yourself...',
                'rows': 4,
                'maxlength': '500',
            }),
        }
        labels = {
            'nickname': 'Nickname/Handle',
            'bio': 'Bio',
        }
        help_texts = {
            'nickname': 'Optional nickname or handle.',
            'bio': 'A short bio about yourself (max 500 characters).',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['sustainability_interests'].initial = self.instance.sustainability_interests or []
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.sustainability_interests = self.cleaned_data.get('sustainability_interests', [])
        if commit:
            instance.save()
        return instance


from django import forms
from .models import UserProfile
from .models import SleepDiary

class UserProfileForm(forms.ModelForm):
    profile_image = forms.ImageField(required=False)

    class Meta:
        model = UserProfile
        fields = ['age', 'gender', 'height', 'weight', 'profile_image']

class DiaryForm(forms.ModelForm):
    class Meta:
        model = SleepDiary
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 4, 'placeholder': '今日の睡眠や感想を書いてみましょう…'})
        }
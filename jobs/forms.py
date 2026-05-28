from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, SeekerProfile, EmployerProfile, Job, Application

class SeekerRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email', 'first_name', 'last_name')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_seeker = True
        if commit:
            user.save()
            SeekerProfile.objects.get_or_create(user=user)
        return user

class EmployerRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    company_name = forms.CharField(max_length=255, required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email',)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_employer = True
        if commit:
            user.save()
            EmployerProfile.objects.get_or_create(
                user=user,
                defaults={'company_name': self.cleaned_data.get('company_name')}
            )
        return user

class SeekerProfileForm(forms.ModelForm):
    class Meta:
        model = SeekerProfile
        fields = ['phone', 'bio', 'skills', 'resume', 'profile_picture']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
            'skills': forms.TextInput(attrs={'placeholder': 'e.g., Python, Django, Javascript'}),
        }

class EmployerProfileForm(forms.ModelForm):
    class Meta:
        model = EmployerProfile
        fields = ['company_name', 'company_website', 'company_description', 'company_logo']
        widgets = {
            'company_description': forms.Textarea(attrs={'rows': 4}),
        }

class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ['title', 'description', 'qualifications', 'responsibilities', 'job_type', 'location', 'salary_min', 'salary_max']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5}),
            'qualifications': forms.Textarea(attrs={'rows': 4}),
            'responsibilities': forms.Textarea(attrs={'rows': 4}),
        }

class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ['cover_letter', 'resume']
        widgets = {
            'cover_letter': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Write a brief cover letter detailing why you are a good fit for this role...'}),
        }

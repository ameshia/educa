from django import forms
from django.forms.models import inlineformset_factory
from .models import Course, Module


ModuleFormSet = inlineformset_factory(Course,
                                      Module,
                                      fields=['title', 'description'],
                                      extra=2,
                                      can_delete=True)


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ['subject', 'title', 'slug', 'overview']

    def clean_slug(self):
        slug = self.cleaned_data['slug']
        if slug in {'mine', 'create'}:
            raise forms.ValidationError('Choose a different course URL name.')
        return slug

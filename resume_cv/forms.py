from django import forms

from resume_cv.models import ResumeCv, ResumeCvTemplate


class ResumeCvForm(forms.ModelForm):
    class Meta:
        model = ResumeCv
        exclude = ("user", "view_count", "is_published", "is_default")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only active templates may be chosen, server-side.
        self.fields["template"].queryset = ResumeCvTemplate.objects.filter(active=True)

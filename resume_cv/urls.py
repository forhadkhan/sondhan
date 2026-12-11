from django.urls import path

from .views import (
    TemplateListView,
    ResumeCVCreateView,
    resume_builder,
    UserResumeListView,
    download_resume,
)

app_name = "resume_cv"

urlpatterns = [
    path("employee/templates", TemplateListView.as_view(), name="templates"),
    path("employee/resume-cv/create", ResumeCVCreateView.as_view(), name="create"),
    path("employee/templates/builder/<uuid:code>", resume_builder, name="builder"),
    path("employee/resumes/", UserResumeListView.as_view(), name="resumes"),
    path("employee/download-as-pdf/<int:id>/", download_resume, name="export.pdf"),
]

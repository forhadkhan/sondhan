from django.urls import include, path

from .views import *
from resume_cv.views import (
    TemplateListView,
    ResumeCVCreateView,
    resume_builder,
    UserResumeListView,
    download_resume,
    load_builder,
    load_template,
    update_builder,
)

app_name = "jobs"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("favorite/", favorite, name="favorite"),
    path("search/", SearchView.as_view(), name="search"),
    path(
        "employer/dashboard/",
        include(
            [
                path("", DashboardView.as_view(), name="employer-dashboard"),
                path("analytics/", AnalyticsView.as_view(), name="employer-analytics"),
                path("all-applicants/", ApplicantsListView.as_view(), name="employer-all-applicants"),
                path("applicants/<int:job_id>/", ApplicantPerJobView.as_view(), name="employer-dashboard-applicants"),
                path(
                    "applied-applicant/<int:job_id>/view/<int:applicant_id>",
                    AppliedApplicantView.as_view(),
                    name="applied-applicant-view",
                ),
                path("mark-filled/<int:job_id>/", filled, name="job-mark-filled"),
                path("send-response/<int:applicant_id>", SendResponseView.as_view(), name="applicant-send-response"),
                path("jobs/create/", JobCreateView.as_view(), name="employer-jobs-create"),
                path("jobs/<int:id>/edit/", JobUpdateView.as_view(), name="employer-jobs-edit"),
                path("company/create/", CompanyCreateView.as_view(), name="company-create"),
                path("company/<int:id>/edit/", CompanyUpdateView.as_view(), name="company-edit"),
            ]
        ),
    ),
    path(
        "employee/",
        include(
            [
                path("my-applications", EmployeeMyJobsListView.as_view(), name="employee-my-applications"),
                path("favorites", FavoriteListView.as_view(), name="employee-favorites"),
                path("resumes/", UserResumeListView.as_view(), name="employee-resumes"),
                path("profile/", EditProfileView.as_view(), name="employee-profile-update"),
                # Resume builder URLs
                path("templates", TemplateListView.as_view(), name="employee-resume-templates"),
                path("resume-cv/create", ResumeCVCreateView.as_view(), name="employee-resume-create"),
                path("templates/builder/<uuid:code>", resume_builder, name="employee-resume-builder"),
                path("download-as-pdf/<int:id>/", download_resume, name="employee-resume-pdf"),
                # AJAX endpoints for builder
                path("templates/load-builder/<int:id>", load_builder, name="employee-resume-load-builder"),
                path("templates/load-template/<int:id>", load_template, name="employee-resume-load-template"),
                path("templates/update-builder/<int:id>", update_builder, name="employee-resume-update-builder"),
            ]
        ),
    ),
    path("apply-job/<int:job_id>/", ApplyJobView.as_view(), name="apply-job"),
    path("jobs/", JobListView.as_view(), name="jobs"),
    path("jobs/<int:id>/", JobDetailsView.as_view(), name="jobs-detail"),
    path("about-us/", AboutUsView.as_view(), name="about-us"),
    path("companies/", CompanyListView.as_view(), name="company-list"),
    path("companies/featured/", FeaturedCompanyListView.as_view(), name="company-featured"),
    path("companies/<int:id>/", CompanyDetailView.as_view(), name="company-detail"),
]

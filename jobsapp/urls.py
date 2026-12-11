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
    resume_delete,
    resume_duplicate,
    resume_rename,
    resume_set_default,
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
                path("company/<int:company_id>/delete/", company_delete, name="company-delete"),
                path("jobs/<int:job_id>/close/", job_close, name="job-close"),
                path("jobs/<int:job_id>/publish/", job_publish, name="job-publish"),
                path("jobs/<int:job_id>/reopen/", job_reopen, name="job-reopen"),
                path("jobs/<int:job_id>/duplicate/", job_duplicate, name="job-duplicate"),
                path("jobs/<int:job_id>/delete/", job_delete, name="job-delete"),
                path("jobs/<int:job_id>/unfill/", unfill, name="job-unfill"),
                path("candidates/", CandidateSearchView.as_view(), name="employer-candidates"),
                path("candidates/<int:seeker_id>/save/", candidate_save_toggle, name="candidate-save-toggle"),
                path("candidates/<int:seeker_id>/invite/", candidate_invite, name="candidate-invite"),
                path("all-applicants/bulk/", applicants_bulk, name="employer-applicants-bulk"),
                path("all-applicants/export/", applicants_csv, name="employer-applicants-csv"),
                path("applicants/<int:applicant_id>/contact/", contact_candidate, name="candidate-contact"),
            ]
        ),
    ),
    path(
        "employee/",
        include(
            [
                path("my-applications", EmployeeMyJobsListView.as_view(), name="employee-my-applications"),
                path("my-applications/<int:applicant_id>/withdraw/", withdraw_application, name="employee-withdraw"),
                path("favorites", FavoriteListView.as_view(), name="employee-favorites"),
                path("notifications/", NotificationListView.as_view(), name="employee-notifications"),
                path("saved-searches/", SavedSearchListView.as_view(), name="employee-saved-searches"),
                path("saved-searches/create/", saved_search_create, name="employee-saved-search-create"),
                path("saved-searches/<int:pk>/delete/", saved_search_delete, name="employee-saved-search-delete"),
                path("resumes/", UserResumeListView.as_view(), name="employee-resumes"),
                path("profile/", EditProfileView.as_view(), name="employee-profile-update"),
                # Resume builder URLs
                path("templates", TemplateListView.as_view(), name="employee-resume-templates"),
                path("resume-cv/create", ResumeCVCreateView.as_view(), name="employee-resume-create"),
                path("templates/builder/<uuid:code>", resume_builder, name="employee-resume-builder"),
                path("download-as-pdf/<int:id>/", download_resume, name="employee-resume-pdf"),
                path("resumes/<int:id>/delete/", resume_delete, name="employee-resume-delete"),
                path("resumes/<int:id>/duplicate/", resume_duplicate, name="employee-resume-duplicate"),
                path("resumes/<int:id>/rename/", resume_rename, name="employee-resume-rename"),
                path("resumes/<int:id>/default/", resume_set_default, name="employee-resume-default"),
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
    path("jobs/<int:job_id>/report/", report_job, name="job-report"),
    path("jobs/<int:job_id>/print/", JobDetailsView.as_view(), name="jobs-detail-print"),
    path("search/suggestions/", search_suggestions, name="search-suggestions"),
    path("about-us/", AboutUsView.as_view(), name="about-us"),
    path("faq/", faq_view, name="faq"),
    path("contact/", contact_view, name="contact"),
    path("companies/", CompanyListView.as_view(), name="company-list"),
    path("companies/featured/", FeaturedCompanyListView.as_view(), name="company-featured"),
    path("companies/<int:id>/", CompanyDetailView.as_view(), name="company-detail"),
    path("companies/<int:company_id>/follow/", company_follow_toggle, name="company-follow"),
]

from django.urls import include, path
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from django.conf import settings
from rest_framework import permissions
from rest_framework.routers import DefaultRouter

from .views import (
    ApplicantsListAPIView,
    ApplicantsPerJobListAPIView,
    AppliedJobsAPIView,
    ApplyJobApiView,
    CompanyViewSet,
    DashboardAPIView,
    EmployerCompanyDetailAPIView,
    EmployerCompanyListCreateAPIView,
    JobCreateAPIView,
    JobViewSet,
    SearchApiView,
    UpdateApplicantStatusAPIView,
    already_applied_api_view,
    favorite_api_view,
)

app_name = "jobs-api"

router = DefaultRouter()
router.register("jobs", JobViewSet)
router.register("companies", CompanyViewSet)

schema_view = get_schema_view(
    openapi.Info(
        title="Sondhan API",
        default_version="v1",
        description="Sondhan API: jobs and companies",
        contact=openapi.Contact(email="support@sondhan.test"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    permission_classes=(permissions.IsAdminUser,),
)

urlpatterns = [
    path("docs/", schema_view.with_ui("swagger", cache_timeout=0), name="schema-swagger-ui"),
    path("redoc/", schema_view.with_ui("redoc", cache_timeout=0), name="schema-redoc"),
    path("search/", SearchApiView.as_view(), name="search"),
    path("apply-job/<int:job_id>/", ApplyJobApiView.as_view(), name="apply-job"),
    path("applied-jobs/", AppliedJobsAPIView.as_view(), name="applied-jobs"),
    path("applied-for-job/<int:job_id>/", already_applied_api_view, name="applied-for-job"),
    path("favorite/", favorite_api_view, name="favorite"),
    path(
        "employer/",
        include(
            [
                path("dashboard/", DashboardAPIView.as_view(), name="employer-dashboard"),
                path("jobs/create/", JobCreateAPIView.as_view(), name="employer-job-create"),
                path("companies/", EmployerCompanyListCreateAPIView.as_view(), name="employer-companies"),
                path("companies/<int:pk>/", EmployerCompanyDetailAPIView.as_view(), name="employer-company-detail"),
                path("applicants/", ApplicantsListAPIView.as_view(), name="employer-applicants-list"),
                path("applicants/<int:job_id>/", ApplicantsPerJobListAPIView.as_view(), name="employer-applicants-per-job-list"),
                path("applicants/<int:applicant_id>/<int:status_code>/update/", UpdateApplicantStatusAPIView.as_view(), name="employer-update-applicant-status"),
            ]
        ),
    ),
]

urlpatterns += router.urls

from django.urls import path

from jobsapp.views import EditProfileView, EmployerProfileEditView
from .views import *

app_name = "accounts"

urlpatterns = [
    path("employee/register/", RegisterEmployeeView.as_view(), name="employee-register"),
    path("employer/register/", RegisterEmployerView.as_view(), name="employer-register"),
    path("employee/profile/update/", EditProfileView.as_view(), name="employee-profile-update"),
    path("employer/profile/update/", EmployerProfileEditView.as_view(), name="employer-profile-update"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("login/", LoginView.as_view(), name="login"),
    path("password-reset/", SondhanPasswordResetView.as_view(), name="password-reset"),
    path("password-reset/done/", SondhanPasswordResetDoneView.as_view(), name="password-reset-done"),
    path(
        "password-reset/confirm/<uidb64>/<token>/",
        SondhanPasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),
    path(
        "password-reset/complete/",
        SondhanPasswordResetCompleteView.as_view(),
        name="password-reset-complete",
    ),
    path("password-change/", SondhanPasswordChangeView.as_view(), name="password-change"),
    path("password-change/done/", SondhanPasswordChangeDoneView.as_view(), name="password-change-done"),
]

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST
from django.views.generic import ListView, UpdateView

from accounts.forms import EmployeeProfileUpdateForm
from accounts.models import User
from jobsapp.decorators import user_is_employee
from jobsapp.models import APPLICANT_WITHDRAWN, Applicant, Favorite, Notification, SavedCandidate, SavedSearch
from utils.validation import parse_int


@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
@method_decorator(user_is_employee, name="dispatch")
class EmployeeMyJobsListView(ListView):
    model = Applicant
    template_name = "jobs/employee/my-applications.html"
    context_object_name = "applicants"
    paginate_by = 6

    def get_queryset(self):
        qs = (
            self.model.objects.select_related("job__company", "job__category")
            .filter(user_id=self.request.user.id)
            .order_by("-created_at")
        )
        status = parse_int(self.request.GET.get("status", ""))
        if status:
            qs = qs.filter(status=status)
        return qs


@require_POST
@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employee
def withdraw_application(request, applicant_id):
    applicant = get_object_or_404(Applicant, id=applicant_id, user=request.user)
    if applicant.status != APPLICANT_WITHDRAWN:
        applicant.status = APPLICANT_WITHDRAWN
        applicant.status_changed_at = timezone.now()
        applicant.save(update_fields=["status", "status_changed_at"])
        messages.success(request, _("Application withdrawn."))
    return HttpResponseRedirect(reverse("jobs:employee-my-applications"))


@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
@method_decorator(user_is_employee, name="dispatch")
class NotificationListView(ListView):
    model = Notification
    template_name = "jobs/employee/notifications.html"
    context_object_name = "notifications"
    paginate_by = 20

    def get_queryset(self):
        qs = self.model.objects.filter(user=self.request.user)
        if self.request.GET.get("mark_read") == "1":
            qs.update(is_read=True)
        return qs


@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
@method_decorator(user_is_employee, name="dispatch")
class SavedSearchListView(ListView):
    model = SavedSearch
    template_name = "jobs/employee/saved-searches.html"
    context_object_name = "saved_searches"

    def get_queryset(self):
        return self.model.objects.filter(user=self.request.user).select_related("category").order_by("-created_at")


@require_POST
@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employee
def saved_search_create(request):
    SavedSearch.objects.create(
        user=request.user,
        keywords=(request.POST.get("keywords") or "").strip(),
        location=(request.POST.get("location") or "").strip(),
        category_id=parse_int(request.POST.get("category")),
        job_type=(request.POST.get("job_type") or "").strip(),
        workplace_type=(request.POST.get("workplace_type") or "").strip(),
    )
    messages.success(request, _("Saved search created."))
    return HttpResponseRedirect(reverse("jobs:employee-saved-searches"))


@require_POST
@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employee
def saved_search_delete(request, pk):
    get_object_or_404(SavedSearch, id=pk, user=request.user).delete()
    messages.success(request, _("Saved search deleted."))
    return HttpResponseRedirect(reverse("jobs:employee-saved-searches"))


class EditProfileView(UpdateView):
    model = User
    form_class = EmployeeProfileUpdateForm
    context_object_name = "employee"
    template_name = "jobs/employee/edit-profile.html"
    success_url = reverse_lazy("accounts:employee-profile-update")

    @method_decorator(login_required(login_url=reverse_lazy("accounts:login")))
    @method_decorator(user_is_employee)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from tags.models import Tag

        context["skill_tags"] = Tag.objects.all().order_by("name")
        return context

    def get(self, request, *args, **kwargs):
        try:
            self.object = self.get_object()
        except Http404:
            raise Http404(_("User doesn't exist."))
        return self.render_to_response(self.get_context_data())

    def get_object(self, queryset=None):
        obj = self.request.user
        if obj is None:
            raise Http404(_("Job doesn't exist."))
        return obj


@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
@method_decorator(user_is_employee, name="dispatch")
class FavoriteListView(ListView):
    model = Favorite
    template_name = "jobs/employee/favorites.html"
    context_object_name = "favorites"
    paginate_by = 12

    def get_queryset(self):
        return (
            self.model.objects.select_related("job__company", "job__category")
            .prefetch_related("job__tags")
            .filter(soft_deleted=False, user=self.request.user)
            .order_by("-created_at")
        )

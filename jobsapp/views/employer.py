from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from accounts.forms import EmployerProfileUpdateForm
from categories.models import Category
from jobsapp.decorators import user_is_employer
from jobsapp.forms import ApplicantResponseForm, CreateJobForm
from jobsapp.matching import rank_applicants
from jobsapp.notifications import notify_applicant_status_changed
from jobsapp.models import Applicant, Company, Job
from tags.models import Tag


class DashboardView(ListView):
    model = Job
    template_name = "jobs/employer/dashboard.html"
    context_object_name = "jobs"
    paginate_by = 10

    @method_decorator(login_required(login_url=reverse_lazy("accounts:login")))
    @method_decorator(user_is_employer)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(self.request, *args, **kwargs)

    def get_queryset(self):
        return self.model.objects.filter(user_id=self.request.user.id).order_by("-created_at")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["companies"] = Company.objects.filter(user_id=self.request.user.id)
        return context


class ApplicantPerJobView(ListView):
    """Applicants of one job, best skill match first."""

    model = Applicant
    template_name = "jobs/employer/applicants.html"
    context_object_name = "applicants"
    paginate_by = 6

    @method_decorator(login_required(login_url=reverse_lazy("accounts:login")))
    @method_decorator(user_is_employer)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(self.request, *args, **kwargs)

    def get_job(self):
        # an employer can only see the applicants of their own jobs
        return get_object_or_404(Job.objects.prefetch_related("tags"), id=self.kwargs["job_id"], user=self.request.user)

    def get_queryset(self):
        self.job = self.get_job()
        applicants = Applicant.objects.filter(job=self.job).select_related("user").order_by("id")
        return rank_applicants(applicants, self.job)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["job"] = self.job
        context["required_skills"] = [tag.name for tag in self.job.tags.all()]
        return context


class AnalyticsView(ListView):
    """Applications per job and counts by status for the logged-in employer."""

    model = Job
    template_name = "jobs/employer/analytics.html"
    context_object_name = "jobs"

    @method_decorator(login_required(login_url=reverse_lazy("accounts:login")))
    @method_decorator(user_is_employer)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(self.request, *args, **kwargs)

    def get_queryset(self):
        return (
            Job.objects.filter(user=self.request.user)
            .select_related("company")
            .annotate(
                total=Count("applicants"),
                pending=Count("applicants", filter=Q(applicants__status=1)),
                accepted=Count("applicants", filter=Q(applicants__status=2)),
                rejected=Count("applicants", filter=Q(applicants__status=3)),
            )
            .order_by("-total", "-created_at")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        jobs = list(context["jobs"])
        context["jobs"] = jobs
        context["totals"] = {
            "jobs": len(jobs),
            "total": sum(j.total for j in jobs),
            "pending": sum(j.pending for j in jobs),
            "accepted": sum(j.accepted for j in jobs),
            "rejected": sum(j.rejected for j in jobs),
        }
        return context


class JobCreateView(CreateView):
    template_name = "jobs/create.html"
    form_class = CreateJobForm
    extra_context = {"title": "Post New Job"}
    success_url = reverse_lazy("jobs:employer-dashboard")

    @method_decorator(login_required(login_url=reverse_lazy("accounts:login")))
    @method_decorator(user_is_employer)
    def dispatch(self, request, *args, **kwargs):
        if not self.request.user.is_authenticated:
            return reverse_lazy("accounts:login")
        if self.request.user.is_authenticated and self.request.user.role != "employer":
            return reverse_lazy("accounts:login")
        return super().dispatch(self.request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["tags"] = Tag.objects.all()
        context["categories"] = Category.objects.all().order_by("name")
        context["companies"] = Company.objects.filter(user_id=self.request.user.id)
        return context

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super(JobCreateView, self).form_valid(form)

    def post(self, request, *args, **kwargs):
        self.object = None
        form = self.get_form()
        if form.is_valid():
            return self.form_valid(form)
        else:
            return self.form_invalid(form)


@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
@method_decorator(user_is_employer, name="dispatch")
class JobUpdateView(UpdateView):
    template_name = "jobs/update.html"
    form_class = CreateJobForm
    extra_context = {"title": "Edit Job"}
    slug_field = "id"
    slug_url_kwarg = "id"
    success_url = reverse_lazy("jobs:employer-dashboard")
    context_object_name = "job"

    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(self.request, *args, **kwargs)

    def get_queryset(self):
        return Job.objects.filter(user_id=self.request.user.id)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["tags"] = Tag.objects.all()
        context["categories"] = Category.objects.all().order_by("name")
        context["companies"] = Company.objects.filter(user_id=self.request.user.id)
        return context

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, "Job updated successfully")
        return super(JobUpdateView, self).form_valid(form)

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = self.get_form()
        if form.is_valid():
            return self.form_valid(form)
        else:
            return self.form_invalid(form)


class ApplicantsListView(ListView):
    model = Applicant
    template_name = "jobs/employer/all-applicants.html"
    context_object_name = "applicants"

    @method_decorator(login_required(login_url=reverse_lazy("accounts:login")))
    @method_decorator(user_is_employer)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(self.request, *args, **kwargs)

    def get_queryset(self):
        # jobs = Job.objects.filter(user_id=self.request.user.id)
        # return self.model.objects.filter(job__user_id=self.request.user.id)
        self.queryset = self.model.objects.filter(job__user_id=self.request.user.id).order_by("id")
        if "status" in self.request.GET and len(self.request.GET.get("status")) > 0:
            self.queryset = self.queryset.filter(status=int(self.request.GET.get("status")))
        return self.queryset


@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employer
@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employer
@require_POST
def filled(request, job_id):
    job = get_object_or_404(Job, user=request.user, id=job_id)
    job.filled = True
    job.save(update_fields=["filled"])
    messages.success(request, "The job is marked as filled.")
    return HttpResponseRedirect(reverse_lazy("jobs:employer-dashboard"))


@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
@method_decorator(user_is_employer, name="dispatch")
class AppliedApplicantView(DetailView):
    model = Applicant
    template_name = "jobs/employer/applied-applicant-view.html"
    context_object_name = "applicant"
    slug_field = "id"
    slug_url_kwarg = "applicant_id"

    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(self.request, *args, **kwargs)

    def get_queryset(self):
        return Applicant.objects.select_related("job__company", "user").filter(
            job_id=self.kwargs["job_id"], job__user=self.request.user
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        rank_applicants([self.object], self.object.job)
        return context


@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
@method_decorator(user_is_employer, name="dispatch")
class SendResponseView(UpdateView):
    """Employer changes the status of an application; the applicant is told by email."""

    model = Applicant
    form_class = ApplicantResponseForm
    http_method_names = ["post"]
    pk_url_kwarg = "applicant_id"

    def get_queryset(self):
        # only applications to the employer's own jobs
        return Applicant.objects.select_related("user", "job").filter(job__user=self.request.user)

    def get_success_url(self):
        return reverse_lazy(
            "jobs:applied-applicant-view",
            kwargs={"job_id": self.object.job_id, "applicant_id": self.object.id},
        )

    def form_valid(self, form):
        old_status = self.get_object().status
        response = super().form_valid(form)
        if self.object.status != old_status:
            notify_applicant_status_changed(self.object)
            messages.success(self.request, "Response was successfully sent")
        else:
            messages.warning(self.request, "Response already sent")
        return response

    def form_invalid(self, form):
        messages.error(self.request, "Invalid response")
        return HttpResponseRedirect(
            reverse_lazy(
                "jobs:applied-applicant-view",
                kwargs={"job_id": self.object.job_id, "applicant_id": self.object.id},
            )
        )


class EmployerProfileEditView(UpdateView):
    form_class = EmployerProfileUpdateForm
    context_object_name = "employer"
    template_name = "jobs/employer/edit-profile.html"
    success_url = reverse_lazy("accounts:employer-profile-update")

    @method_decorator(login_required(login_url=reverse_lazy("accounts:login")))
    @method_decorator(user_is_employer)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(self.request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        try:
            self.object = self.get_object()
        except Http404:
            raise Http404("User doesn't exists")
        return self.render_to_response(self.get_context_data())

    def get_object(self, queryset=None):
        obj = self.request.user
        if obj is None:
            raise Http404("Job doesn't exists")
        return obj

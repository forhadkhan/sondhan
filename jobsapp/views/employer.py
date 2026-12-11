from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from utils.validation import parse_int
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from accounts.forms import EmployerProfileUpdateForm
from accounts.models import User
from categories.models import Category
from jobsapp.decorators import user_is_employer
from jobsapp.forms import ApplicantResponseForm, CreateJobForm
from jobsapp.matching import parse_skills, rank_applicants, skill_match
from jobsapp.notifications import notify_applicant_status_changed
from jobsapp.models import APPLICANT_PENDING, Applicant, Company, Job, JobStatus, SavedCandidate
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
        return (
            self.model.objects.filter(user_id=self.request.user.id)
            .select_related("company", "category")
            .prefetch_related("tags")
            .annotate(
                applicants_count=Count("applicants", distinct=True),
                pending_count=Count("applicants", filter=Q(applicants__status=APPLICANT_PENDING), distinct=True),
            )
            .order_by("-created_at")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["companies"] = Company.objects.filter(user_id=self.request.user.id).annotate(
            open_jobs=Count("jobs", filter=Q(jobs__status="published", jobs__filled=False), distinct=True)
        )
        since = timezone.now() - timezone.timedelta(days=7)
        context["new_applications_count"] = Applicant.objects.filter(
            job__user_id=self.request.user.id, status=APPLICANT_PENDING, created_at__gte=since
        ).count()
        context["pending_count"] = Applicant.objects.filter(job__user_id=self.request.user.id, status=APPLICANT_PENDING).count()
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
                shortlisted=Count("applicants", filter=Q(applicants__status=4)),
                interview=Count("applicants", filter=Q(applicants__status=5)),
                offer=Count("applicants", filter=Q(applicants__status=6)),
                hired=Count("applicants", filter=Q(applicants__status=7)),
                withdrawn=Count("applicants", filter=Q(applicants__status=8)),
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
            "shortlisted": sum(j.shortlisted for j in jobs),
            "interview": sum(j.interview for j in jobs),
            "offer": sum(j.offer for j in jobs),
            "hired": sum(j.hired for j in jobs),
            "withdrawn": sum(j.withdrawn for j in jobs),
        }
        context["conversions"] = {
            j.title: (round(100 * (j.accepted + j.hired) / j.total, 1) if j.total else 0) for j in jobs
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

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["tags"] = Tag.objects.all().order_by("name")
        context["categories"] = Category.objects.all().order_by("name")
        context["companies"] = Company.objects.filter(user_id=self.request.user.id)
        context["no_company"] = not context["companies"].exists()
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

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["tags"] = Tag.objects.all().order_by("name")
        context["categories"] = Category.objects.all().order_by("name")
        context["companies"] = Company.objects.filter(user_id=self.request.user.id)
        return context

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, _("Job updated successfully."))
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
    paginate_by = 20

    @method_decorator(login_required(login_url=reverse_lazy("accounts:login")))
    @method_decorator(user_is_employer)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(self.request, *args, **kwargs)

    def get_queryset(self):
        qs = (
            self.model.objects.select_related("user", "job__company")
            .filter(job__user_id=self.request.user.id)
            .order_by("-created_at", "-id")
        )
        status = parse_int(self.request.GET.get("status", ""))
        if status:
            qs = qs.filter(status=status)
        job_id = parse_int(self.request.GET.get("job", ""))
        if job_id:
            qs = qs.filter(job_id=job_id)
        q = (self.request.GET.get("q") or "").strip()
        if q:
            qs = qs.filter(
                Q(user__first_name__icontains=q) | Q(user__last_name__icontains=q) | Q(user__skills__icontains=q)
            )
        sort = self.request.GET.get("sort", "")
        if sort == "date":
            qs = qs.order_by("created_at", "id")
        elif sort == "match":
            # Rank per job is ambiguous across jobs; best effort: order by job then existing rank in template.
            qs = qs.order_by("job_id", "created_at")
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["jobs"] = Job.objects.filter(user=self.request.user).order_by("-created_at")
        context["query"] = self.request.GET.copy()
        view_mode = self.request.GET.get("view", "grid")
        context["view_mode"] = view_mode if view_mode in ("grid", "list") else "grid"
        return context


@require_POST
def applicants_bulk(request):
    """Accept/reject several applications at once (owner-scoped)."""
    from jobsapp.models import APPLICANT_ACCEPTED, APPLICANT_REJECTED

    if not request.user.is_authenticated or getattr(request.user, "role", "") != "employer":
        return HttpResponseRedirect(reverse_lazy("accounts:login"))
    ids = request.POST.getlist("applicant_ids")
    action = request.POST.get("action", "")
    codes = {"accept": APPLICANT_ACCEPTED, "reject": APPLICANT_REJECTED}
    if action in codes and ids:
        qs = Applicant.objects.filter(id__in=[i for i in (parse_int(x) for x in ids) if i], job__user=request.user)
        for applicant in qs:
            applicant.status = codes[action]
            applicant.save(update_fields=["status", "status_changed_at"])
            notify_applicant_status_changed(applicant, request)
        messages.success(request, _("Selected applications updated."))
    return HttpResponseRedirect(reverse_lazy("jobs:employer-all-applicants"))


@require_POST
def applicants_csv(request):
    """Owner-scoped streaming CSV download of the applicant list."""
    import csv
    import io
    from django.http import StreamingHttpResponse

    if not request.user.is_authenticated or getattr(request.user, "role", "") != "employer":
        return HttpResponseRedirect(reverse_lazy("accounts:login"))

    def rows():
        buf = io.StringIO()
        writer = csv.writer(buf)
        yield buf.getvalue()
        buf.truncate(0); buf.seek(0)
        writer.writerow(["applicant", "email", "job", "company", "status", "match_percent", "applied_at"])
        yield buf.getvalue()
        buf.truncate(0); buf.seek(0)
        qs = (
            Applicant.objects.select_related("user", "job__company")
            .prefetch_related("job__tags")
            .filter(job__user=request.user)
            .order_by("-created_at")
        )
        for applicant in qs:
            percent, _m, _x = skill_match([t.name for t in applicant.job.tags.all()], parse_skills(applicant.user.skills))
            writer.writerow([
                applicant.user.get_full_name(), applicant.user.email, applicant.job.title,
                applicant.job.company.name, applicant.get_status, percent or "", applicant.created_at.isoformat(),
            ])
            yield buf.getvalue()
            buf.truncate(0); buf.seek(0)

    response = StreamingHttpResponse(rows(), content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="applicants.csv"'
    return response


class CandidateSearchView(ListView):
    """Talent pool: opt-in public seeker profiles, optionally filtered by skill."""

    model = User
    template_name = "jobs/employer/candidates.html"
    context_object_name = "candidates"
    paginate_by = 12

    @method_decorator(login_required(login_url=reverse_lazy("accounts:login")))
    @method_decorator(user_is_employer)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        qs = User.objects.filter(role="employee", profile_public=True).order_by("first_name", "last_name")
        skill = (self.request.GET.get("skill") or "").strip()
        if skill:
            qs = qs.filter(skills__icontains=skill)
        applied_ids = Applicant.objects.filter(job__user=self.request.user).values_list("user_id", flat=True)
        if self.request.GET.get("hide_applied") == "1":
            qs = qs.exclude(id__in=applied_ids)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["saved_ids"] = set(
            SavedCandidate.objects.filter(employer=self.request.user).values_list("seeker_id", flat=True)
        )
        context["query"] = self.request.GET.copy()
        context["jobs"] = Job.objects.filter(user=self.request.user).order_by("-created_at")
        return context


@require_POST
@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employer
def candidate_save_toggle(request, seeker_id):
    seeker = get_object_or_404(User, id=seeker_id, role="employee", profile_public=True)
    obj, created = SavedCandidate.objects.get_or_create(employer=request.user, seeker=seeker)
    if not created:
        obj.delete()
        messages.success(request, _("Removed from saved candidates."))
    else:
        messages.success(request, _("Candidate saved."))
    return HttpResponseRedirect(reverse_lazy("jobs:employer-candidates"))


@require_POST
@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employer
def candidate_invite(request, seeker_id):
    from jobsapp.notifications import create_notification

    seeker = get_object_or_404(User, id=seeker_id, role="employee", profile_public=True)
    job_id = parse_int(request.POST.get("job_id"))
    job = Job.objects.filter(id=job_id, user=request.user).first() if job_id else None
    if job is None:
        messages.error(request, _("Choose one of your jobs to invite them to."))
        return HttpResponseRedirect(reverse_lazy("jobs:employer-candidates"))
    create_notification(
        seeker,
        _("Invitation to apply: %(title)s") % {"title": job.title},
        _("You were invited to apply for this position."),
        job.get_absolute_url(),
    )
    messages.success(request, _("Invitation sent."))
    return HttpResponseRedirect(reverse_lazy("jobs:employer-candidates"))


@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employer
@require_POST
def filled(request, job_id):
    from django.db.models import F

    job = get_object_or_404(Job, user=request.user, id=job_id)
    if not job.filled:
        job.filled = True
        job.save(update_fields=["filled"])
        Job.objects.filter(pk=job.pk).update(filled_count=F("filled_count") + 1)
        from jobsapp.notifications import notify_job_filled

        notify_job_filled(job, request)
    messages.success(request, _("The job is marked as filled."))
    return HttpResponseRedirect(reverse_lazy("jobs:employer-dashboard"))


@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employer
@require_POST
def unfill(request, job_id):
    job = get_object_or_404(Job, user=request.user, id=job_id)
    job.filled = False
    job.save(update_fields=["filled"])
    messages.success(request, _("Job reopened (no longer marked filled)."))
    return HttpResponseRedirect(reverse_lazy("jobs:employer-dashboard"))


def _own_job(request, job_id):
    return get_object_or_404(Job, user=request.user, id=job_id)


@require_POST
@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employer
def job_close(request, job_id):
    job = _own_job(request, job_id)
    job.status = JobStatus.CLOSED
    job.save(update_fields=["status", "updated_at"])
    messages.success(request, _("Job closed."))
    return HttpResponseRedirect(reverse_lazy("jobs:employer-dashboard"))


@require_POST
@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employer
def job_publish(request, job_id):
    job = _own_job(request, job_id)
    if job.application_deadline <= timezone.now():
        messages.error(request, _("Extend the deadline before publishing."))
        return HttpResponseRedirect(reverse_lazy("jobs:employer-jobs-edit", kwargs={"id": job.id}))
    job.status = JobStatus.PUBLISHED
    job.filled = False
    job.save(update_fields=["status", "filled", "updated_at"])
    messages.success(request, _("Job published."))
    return HttpResponseRedirect(reverse_lazy("jobs:employer-dashboard"))


@require_POST
@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employer
def job_reopen(request, job_id):
    return job_publish(request, job_id)


@require_POST
@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employer
def job_duplicate(request, job_id):
    import copy as _copy
    from datetime import timedelta as _td

    job = _own_job(request, job_id)
    tags = list(job.tags.all())
    job.pk = None
    job.id = None
    job.slug = ""
    job.status = JobStatus.DRAFT
    job.filled = False
    job.filled_count = 0
    job.views_count = 0
    job.application_deadline = timezone.now() + _td(days=30)
    job.save()
    job.tags.set(tags)
    messages.success(request, _("Job duplicated as a draft with a fresh deadline."))
    return HttpResponseRedirect(reverse_lazy("jobs:employer-dashboard"))


@require_POST
@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employer
def job_delete(request, job_id):
    job = _own_job(request, job_id)
    job.delete()
    messages.success(request, _("Job deleted."))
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
        if self.object.status != old_status or form.cleaned_data.get("comment"):
            sent = notify_applicant_status_changed(self.object, self.request)
            if sent:
                messages.success(self.request, _("Response was successfully sent."))
            else:
                messages.warning(self.request, _("Response saved, but the email could not be sent."))
        else:
            messages.warning(self.request, _("Response already sent."))
        return response

    def form_invalid(self, form):
        messages.error(self.request, _("Invalid response"))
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


@require_POST
@login_required(login_url=reverse_lazy("accounts:login"))
@user_is_employer
def contact_candidate(request, applicant_id):
    """In-platform contact: notify the candidate inside Sondhan (recorded)."""
    from jobsapp.notifications import create_notification

    applicant = get_object_or_404(Applicant, id=applicant_id, job__user=request.user)
    message_text = (request.POST.get("message") or "").strip()
    if message_text:
        create_notification(
            applicant.user,
            _("Message about %(title)s") % {"title": applicant.job.title},
            message_text[:1000],
            reverse_lazy("jobs:employee-my-applications"),
        )
        messages.success(request, _("Message sent to the candidate inside Sondhan."))
    return HttpResponseRedirect(
        reverse_lazy("jobs:applied-applicant-view", kwargs={"job_id": applicant.job_id, "applicant_id": applicant.id})
    )

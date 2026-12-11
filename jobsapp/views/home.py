from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import Http404, HttpResponseRedirect, JsonResponse, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, TemplateView

from accounts.models import User
from categories.models import Category
from tags.models import Tag
from utils.validation import parse_int
from ..decorators import user_is_employee
from ..forms import ApplyJobForm, ContactForm
from ..matching import match_for_user, parse_skills, skill_match
from ..models import Applicant, Company, Favorite, FollowCompany, Job


def live_jobs_qs():
    return Job.objects.live().select_related("company", "category").prefetch_related("tags")


def apply_job_filters(qs, params):
    """Shared guarded filters for web search/list. Bad ints filter to empty, never 500."""
    category = params.get("category", "")
    if category:
        cat_id = parse_int(category)
        qs = qs.filter(category_id=cat_id) if cat_id is not None else qs.none()
    job_type = params.get("type", "")
    if job_type:
        qs = qs.filter(type=job_type)
    workplace = params.get("workplace", "") or params.get("workplace_type", "")
    if workplace:
        qs = qs.filter(workplace_type=workplace)
    level = params.get("experience_level", "") or params.get("level", "")
    if level:
        qs = qs.filter(experience_level=level)
    salary_min = parse_int(params.get("salary_min", ""))
    if salary_min:
        qs = qs.filter(Q(salary_min__gte=salary_min) | Q(salary__gte=salary_min))
    posted_days = parse_int(params.get("posted_days", ""))
    if posted_days:
        qs = qs.filter(created_at__gte=timezone.now() - timedelta(days=posted_days))
    if params.get("closing_soon") in ("1", "true", "True"):
        qs = qs.filter(application_deadline__lte=timezone.now() + timedelta(days=7))
    tags = params.get("tags", "")
    try:
        tag_list = params.getlist("tags")
        if len(tag_list) > 1:
            tags = ",".join(tag_list)
    except Exception:
        pass
    if tags:
        tag_ids = [parse_int(t) for t in str(tags).split(",")]
        tag_ids = [t for t in tag_ids if t is not None]
        qs = qs.filter(tags__id__in=tag_ids).distinct() if tag_ids else qs.none()
    return qs


def apply_search(qs, params):
    location = params.get("location", "")
    position = params.get("position", "") or params.get("q", "")
    if location:
        qs = qs.filter(location__icontains=location)
    if position:
        qs = qs.filter(
            Q(title__icontains=position)
            | Q(company__name__icontains=position)
            | Q(tags__name__icontains=position)
            | Q(description__icontains=position)
        ).distinct()
    return qs


def apply_sort(qs, params):
    sort = params.get("sort", "")
    if sort == "deadline":
        return qs.order_by("application_deadline", "-created_at")
    if sort == "salary":
        return qs.order_by("-salary_max", "-salary_min", "-salary", "-created_at")
    return qs.order_by("-created_at", "-id")


class HomeView(ListView):
    model = Job
    template_name = "home.html"
    context_object_name = "jobs"

    def get_queryset(self):
        return live_jobs_qs().order_by("-created_at")[:6]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        now = timezone.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        context["trendings"] = live_jobs_qs().filter(created_at__gte=month_start)[:3]
        context["categories"] = (
            Category.objects.annotate(
                open_jobs=Count(
                    "jobs",
                    filter=Q(
                        jobs__status="published", jobs__filled=False, jobs__application_deadline__gt=now
                    ),
                )
            )
            .filter(open_jobs__gt=0)
            .order_by("-open_jobs", "name")[:4]
        )
        context["live_jobs_count"] = Job.objects.live().count()
        context["companies_count"] = Company.objects.count()
        context["candidates_count"] = User.objects.filter(role="employee").count()
        context["new_jobs_count"] = Job.objects.live().filter(created_at__gte=month_start).count()
        # Recommended row for signed-in seekers with skills.
        recommended = []
        if self.request.user.is_authenticated and getattr(self.request.user, "role", "") == "employee":
            have = parse_skills(self.request.user.skills)
            if have:
                scored = []
                for job in live_jobs_qs()[:200]:
                    percent, matched, missing = skill_match([t.name for t in job.tags.all()], have)
                    if percent:
                        job.match_percent, job.matched_skills = percent, matched
                        scored.append(job)
                recommended = sorted(scored, key=lambda j: -j.match_percent)[:6]
        context["recommended_jobs"] = recommended
        return context


class AboutUsView(TemplateView):
    template_name = "about_us.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["open_jobs_count"] = Job.objects.live().count()
        context["companies_count"] = Company.objects.count()
        return context


class SearchView(ListView):
    model = Job
    template_name = "jobs/search.html"
    context_object_name = "jobs"
    paginate_by = 9

    def get_queryset(self):
        qs = live_jobs_qs()
        qs = apply_search(qs, self.request.GET)
        qs = apply_job_filters(qs, self.request.GET)
        return apply_sort(qs, self.request.GET)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.all().order_by("name")
        context["tags"] = Tag.objects.all().order_by("name")
        context["query"] = self.request.GET.copy()
        if self.request.user.is_authenticated and getattr(self.request.user, "role", "") == "employee":
            for job in context["jobs"]:
                job.match_percent, job.matched_skills, job.missing_skills = match_for_user(job, self.request.user)
        return context


class JobListView(ListView):
    model = Job
    template_name = "jobs/jobs.html"
    context_object_name = "jobs"
    paginate_by = 9

    def get_queryset(self):
        qs = live_jobs_qs()
        qs = apply_search(qs, self.request.GET)
        qs = apply_job_filters(qs, self.request.GET)
        return apply_sort(qs, self.request.GET)

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        data["total_jobs"] = Job.objects.live().count()
        data["categories"] = Category.objects.all().order_by("name")
        data["tags"] = Tag.objects.all().order_by("name")
        data["query"] = self.request.GET.copy()
        recent_ids = self.request.session.get("recently_viewed_jobs", [])
        data["recently_viewed"] = Job.objects.live().filter(id__in=recent_ids) if recent_ids else []
        if self.request.user.is_authenticated and getattr(self.request.user, "role", "") == "employee":
            for job in data["jobs"]:
                job.match_percent, job.matched_skills, job.missing_skills = match_for_user(job, self.request.user)
        return data


class JobDetailsView(DetailView):
    model = Job
    template_name = "jobs/details.html"
    context_object_name = "job"
    pk_url_kwarg = "id"

    def get_object(self, queryset=None):
        obj = get_object_or_404(Job.objects.select_related("company", "category").prefetch_related("tags"), id=self.kwargs.get("id"))
        # Non-live jobs 404 for everyone except the owner (and staff).
        if not obj.is_live:
            user = self.request.user
            if not (user.is_authenticated and (user.id == obj.user_id or user.is_staff)):
                raise Http404(_("Job doesn't exist."))
        return obj

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        # Recently viewed (session, bot-naive demo tracking)
        try:
            viewed = list(request.session.get("recently_viewed_jobs", []))
            if self.object.id in viewed:
                viewed.remove(self.object.id)
            viewed.insert(0, self.object.id)
            request.session["recently_viewed_jobs"] = viewed[:10]
        except Exception:
            pass
        if request.user.id != self.object.user_id:
            from django.db.models import F

            Job.objects.filter(pk=self.object.pk).update(views_count=F("views_count") + 1)
        context = self.get_context_data(object=self.object)
        return self.render_to_response(context)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        job = self.object
        user = self.request.user
        context["is_applied"] = bool(user.is_authenticated and Applicant.objects.filter(user=user, job=job).exists())
        context["apply_form"] = ApplyJobForm(user=user) if user.is_authenticated and getattr(user, "role", "") == "employee" else None
        context["screening_questions"] = [q.strip() for q in (job.screening_questions or "").splitlines() if q.strip()]
        if user.is_authenticated and getattr(user, "role", "") == "employee":
            context["match_percent"], context["matched_skills"], context["missing_skills"] = match_for_user(job, user)
        context["is_following_company"] = bool(
            user.is_authenticated and FollowCompany.objects.filter(user=user, company=job.company).exists()
        )
        context["similar_jobs"] = live_jobs_qs().exclude(id=job.id).filter(category=job.category)[:3] if job.category_id else []
        context["more_from_company"] = live_jobs_qs().exclude(id=job.id).filter(company=job.company)[:3]
        return context


class ApplyJobView(CreateView):
    model = Applicant
    form_class = ApplyJobForm
    slug_field = "job_id"
    slug_url_kwarg = "job_id"

    @method_decorator(login_required(login_url=reverse_lazy("accounts:login")))
    @method_decorator(user_is_employee)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        return HttpResponseNotAllowed(self._allowed_methods())

    def _job(self):
        # The job always comes from the URL, and must be live.
        return get_object_or_404(Job.objects.live(), id=self.kwargs["job_id"])

    def post(self, request, *args, **kwargs):
        self.job = self._job()
        form = self.get_form()
        form.fields["resume"].queryset = form.fields["resume"].queryset.filter(user=request.user)
        if form.is_valid():
            return self.form_valid(form)
        messages.error(request, _("Please fix the errors below and try again."))
        return HttpResponseRedirect(reverse("jobs:jobs-detail", kwargs={"id": self.job.id}))

    def get_success_url(self):
        return reverse("jobs:jobs-detail", kwargs={"id": self.kwargs["job_id"]})

    def form_valid(self, form):
        job = self.job
        if Applicant.objects.filter(user_id=self.request.user.id, job_id=job.id).exists():
            messages.info(self.request, _("You already applied for this job."))
            return HttpResponseRedirect(self.get_success_url())
        applicant = form.save(commit=False)
        applicant.user = self.request.user
        applicant.job = job
        applicant.cover_letter = form.cleaned_data.get("cover_letter", "") or ""
        applicant.screening_answers = form.cleaned_data.get("screening_answers", "") or ""
        applicant.save()
        messages.success(self.request, _("Successfully applied for the job!"))
        from ..notifications import notify_application_submitted, notify_new_application

        notify_application_submitted(applicant, self.request)
        notify_new_application(applicant, self.request)
        return HttpResponseRedirect(self.get_success_url())


@require_POST
def favorite(request):
    if not request.user.is_authenticated:
        return JsonResponse(data={"auth": False, "status": "error", "message": _("Sign in to save jobs.")}, status=401)
    if getattr(request.user, "role", "") != "employee":
        return JsonResponse(data={"auth": True, "status": "error", "message": _("Only job seekers can save jobs.")}, status=403)
    job_id = parse_int(request.POST.get("job_id"))
    if job_id is None:
        return JsonResponse(data={"auth": True, "status": "error", "message": _("No job was selected.")}, status=400)
    job = get_object_or_404(Job, id=job_id)
    fav = Favorite.objects.filter(job=job, user=request.user).first()
    if fav and not fav.soft_deleted:
        fav.soft_deleted = True
        fav.save(update_fields=["soft_deleted"])
        return JsonResponse(data={"auth": True, "status": "removed", "message": _("Job removed from your favorite list.")})
    if fav:
        fav.soft_deleted = False
        fav.save(update_fields=["soft_deleted"])
    else:
        Favorite.objects.create(job=job, user=request.user)
    return JsonResponse(data={"auth": True, "status": "added", "message": _("Job added to your favorite list.")})


def search_suggestions(request):
    """Autocomplete JSON over the small Tag/Company tables."""
    q = (request.GET.get("q") or "").strip()
    if not q:
        return JsonResponse({"tags": [], "companies": []})
    tags = list(Tag.objects.filter(name__icontains=q).order_by("name")[:8].values_list("name", flat=True))
    companies = list(Company.objects.filter(name__icontains=q).order_by("name")[:8].values_list("name", flat=True))
    return JsonResponse({"tags": tags, "companies": companies})


def _simple_page(request, template):
    from django.shortcuts import render

    return render(request, template)


def faq_view(request):
    return _simple_page(request, "faq.html")


def contact_view(request):
    from django.shortcuts import render

    from accounts.views import _client_ip, _throttle_blocked, _throttle_hit

    if request.method == "POST":
        form = ContactForm(request.POST)
        # Honeypot filled: silently drop, confirm nothing.
        if (request.POST.get("company_website") or "").strip():
            return HttpResponseRedirect(reverse("jobs:home"))
        key = f"contact:{_client_ip(request)}"
        if _throttle_blocked(key, 10):
            form.add_error(None, _("Too many messages. Please wait a while and try again."))
            return render(request, "contact.html", {"form": form}, status=429)
        if form.is_valid():
            _throttle_hit(key, 3600)
            data = form.cleaned_data
            from django.core.mail import send_mail

            try:
                send_mail(
                    subject=_("%(subject)s: from %(name)s") % {"subject": data["subject"], "name": data["name"]},
                    message=f"From: {data['name']} <{data['email']}>\nSubject: {data['subject']}\n\n{data['message']}",
                    from_email=None,
                    recipient_list=["support@sondhan.test"],
                )
                messages.success(request, _("Thanks, your message was sent."))
            except Exception:
                messages.warning(request, _("Your message could not be sent right now. Email support@sondhan.test instead."))
            return HttpResponseRedirect(reverse("jobs:contact"))
    else:
        form = ContactForm()
    return render(request, "contact.html", {"form": form})

from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from jobsapp.decorators import user_is_employer
from jobsapp.forms import CompanyForm
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST
from jobsapp.models import Company, FollowCompany, Job, ReportJob


class CompanyListView(ListView):
    model = Company
    template_name = "jobs/company/list.html"
    context_object_name = "companies"
    paginate_by = 12

    def get_queryset(self):
        from django.db.models import Count, Q
        from django.utils import timezone

        queryset = Company.objects.annotate(open_jobs=Count('jobs', filter=Q(jobs__status='published', jobs__filled=False, jobs__application_deadline__gt=timezone.now()), distinct=True))
        # Filter by industry if provided
        industry = self.request.GET.get("industry", "")
        if industry:
            queryset = queryset.filter(industry__icontains=industry)
        q = self.request.GET.get("q", "")
        if q:
            queryset = queryset.filter(name__icontains=q)
        return queryset


class FeaturedCompanyListView(ListView):
    model = Company
    template_name = "jobs/company/featured.html"
    context_object_name = "companies"
    paginate_by = 12

    def get_queryset(self):
        from django.db.models import Count, Q
        from django.utils import timezone

        return Company.objects.filter(featured=True).annotate(open_jobs=Count('jobs', filter=Q(jobs__status='published', jobs__filled=False, jobs__application_deadline__gt=timezone.now()), distinct=True))


class CompanyDetailView(DetailView):
    model = Company
    template_name = "jobs/company/detail.html"
    context_object_name = "company"
    pk_url_kwarg = "id"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Get all active jobs for this company
        context["jobs"] = Job.objects.live().filter(company=self.object).order_by("-created_at")
        context["is_following"] = bool(
            self.request.user.is_authenticated
            and FollowCompany.objects.filter(user=self.request.user, company=self.object).exists()
        )
        context["total_jobs"] = context["jobs"].count()
        return context

    def get_object(self, queryset=None):
        obj = super(CompanyDetailView, self).get_object(queryset=queryset)
        if obj is None:
            raise Http404("Company doesn't exist")
        return obj


@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
@method_decorator(user_is_employer, name="dispatch")
class CompanyCreateView(CreateView):
    template_name = "jobs/company/create.html"
    form_class = CompanyForm
    extra_context = {"title": "Create Company Profile"}
    success_url = reverse_lazy("jobs:employer-dashboard")

    def dispatch(self, request, *args, **kwargs):
        if not self.request.user.is_authenticated:
            return reverse_lazy("accounts:login")
        if self.request.user.is_authenticated and self.request.user.role != "employer":
            return reverse_lazy("accounts:login")
        return super().dispatch(self.request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, _("Company profile created successfully."))
        return super(CompanyCreateView, self).form_valid(form)


@method_decorator(login_required(login_url=reverse_lazy("accounts:login")), name="dispatch")
@method_decorator(user_is_employer, name="dispatch")
class CompanyUpdateView(UpdateView):
    template_name = "jobs/company/update.html"
    form_class = CompanyForm
    extra_context = {"title": "Edit Company Profile"}
    slug_field = "id"
    slug_url_kwarg = "id"
    success_url = reverse_lazy("jobs:employer-dashboard")
    context_object_name = "company"

    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(self.request, *args, **kwargs)

    def get_queryset(self):
        # Only allow users to edit their own companies
        return Company.objects.filter(user_id=self.request.user.id)

    def form_valid(self, form):
        messages.success(self.request, _("Company profile updated successfully."))
        return super(CompanyUpdateView, self).form_valid(form)



@require_POST
@login_required(login_url=reverse_lazy("accounts:login"))
def company_follow_toggle(request, company_id):
    company = get_object_or_404(Company, id=company_id)
    follow, created = FollowCompany.objects.get_or_create(user=request.user, company=company)
    if not created:
        follow.delete()
    return HttpResponseRedirect(company.get_absolute_url())


@require_POST
@login_required(login_url=reverse_lazy("accounts:login"))
def company_delete(request, company_id):
    company = get_object_or_404(Company, id=company_id, user=request.user)
    company.delete()
    messages.success(request, _("Company deleted."))
    return HttpResponseRedirect(reverse_lazy("jobs:employer-dashboard"))


@require_POST
@login_required(login_url=reverse_lazy("accounts:login"))
def report_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    ReportJob.objects.create(
        user=request.user, job=job,
        reason=(request.POST.get("reason") or "Other").strip()[:200],
        detail=(request.POST.get("detail") or "").strip(),
    )
    messages.success(request, _("Thanks, your report was recorded."))
    return HttpResponseRedirect(job.get_absolute_url())

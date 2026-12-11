import json

from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, render, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.decorators.http import require_GET, require_POST
from django.views.generic import ListView

from jobsapp.decorators import user_is_employee

# Create your views here.
from jobsapp.mixins import EmployeeRequiredMixin
from resume_cv.forms import ResumeCvForm
from resume_cv.models import ResumeCvTemplate, ResumeCvCategory, ResumeCv
from utils.pdf import html_to_pdf


class TemplateListView(ListView):
    """
    Get list of templates to create resume/cv
    """

    model = ResumeCvTemplate
    context_object_name = "templates"
    template_name = "resumes/templates.html"

    def get_queryset(self):
        qs = self.model.objects.filter(active=True)
        from utils.validation import parse_int

        category_id = parse_int(self.request.GET.get("category", ""))
        if category_id:
            qs = qs.filter(category_id=category_id)
        return qs

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        data["categories"] = ResumeCvCategory.objects.all()
        return data


class ResumeCVCreateView(LoginRequiredMixin, EmployeeRequiredMixin, View):
    """
    Create resume/cv
    """

    form_class = ResumeCvForm

    def post(self, request):
        f = ResumeCvForm(request.POST)
        if f.is_valid():
            template = f.cleaned_data.get("template")
            if template is not None and not template.active:
                messages.error(request, _("Choose an available template and give your resume a name."))
                return redirect(reverse_lazy("jobs:employee-resume-templates"))
            f.instance.user = request.user
            r = f.save()
            from django.urls import reverse

            return redirect(reverse("jobs:employee-resume-builder", kwargs={"code": r.code}))
        messages.error(request, _("Choose a template and give your resume a name."))
        return redirect(reverse_lazy("jobs:employee-resume-templates"))


@login_required
@require_GET
def resume_builder(request, code):
    """
    Resume builder
    """
    resume = get_object_or_404(ResumeCv, code=code, user=request.user)
    templates = ResumeCvTemplate.objects.filter(active=True)
    token = get_token(request)
    return render(request, "resumes/builder.html", {"resume": resume, "templates": templates, "token": token})


@login_required
@require_POST
def update_builder(request, id):
    """
    Save the builder canvas (HTML and CSS) for one of the signed-in user's resumes.
    """
    resume = get_object_or_404(ResumeCv, id=id, user=request.user)
    try:
        data = json.loads(request.body or b"{}")
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "The save request was not valid JSON."}, status=400)
    if not isinstance(data, dict):
        return JsonResponse({"error": "The save request was not valid JSON."}, status=400)

    content = data.get("gjs-html")
    style = data.get("gjs-css")
    if content is not None:
        if not isinstance(content, str) or len(content) > 2_000_000:
            return JsonResponse({"error": "The resume content is too large."}, status=400)
        resume.content = content
    if style is not None:
        if not isinstance(style, str) or len(style) > 2_000_000:
            return JsonResponse({"error": "The resume style is too large."}, status=400)
        resume.style = style
    resume.save()
    return JsonResponse({"success": "Updated successfully"})


@login_required
@require_GET
def load_builder(request, id):
    """
    Load the saved canvas, or the template's starting content, into the builder.
    """
    resume = get_object_or_404(ResumeCv, id=id, user=request.user)
    return JsonResponse(
        {
            "gjs-html": resume.content if resume.content else resume.template.content,
            "gjs-css": resume.style if resume.style else resume.template.style,
        }
    )


@login_required
@user_is_employee
@require_GET
def load_template(request, id):
    """
    Return one active template's starting content, for the "Change templates" dialog.
    """
    template = get_object_or_404(ResumeCvTemplate, id=id, active=True)
    return JsonResponse({"content": template.content or "", "style": template.style or ""})


class UserResumeListView(LoginRequiredMixin, EmployeeRequiredMixin, ListView):
    model = ResumeCv
    template_name = "resumes/user_resumes.html"
    context_object_name = "resumes"

    def get_queryset(self):
        return self.model.objects.filter(user_id=self.request.user.id).order_by("-id")


@login_required
@user_is_employee
def download_resume(request, id):
    resume = get_object_or_404(ResumeCv, id=id, user=request.user)
    html = resume.content or resume.template.content or ""
    pdf_file = html_to_pdf(html)

    # Keep the download name ASCII and free of quotes so the header is always valid.
    safe_name = "".join(char for char in resume.name if char.isalnum() or char in " -_").strip() or "resume"
    response = HttpResponse(pdf_file, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{safe_name}.pdf"'
    return response



@require_POST
@login_required
@user_is_employee
def resume_delete(request, id):
    resume = get_object_or_404(ResumeCv, id=id, user=request.user)
    resume.delete()
    messages.success(request, _("Resume deleted."))
    from django.urls import reverse_lazy as _rl

    return redirect(_rl("jobs:employee-resumes"))


@require_POST
@login_required
@user_is_employee
def resume_duplicate(request, id):
    from django.urls import reverse_lazy as _rl

    resume = get_object_or_404(ResumeCv, id=id, user=request.user)
    resume.pk = None
    resume.id = None
    resume.name = (resume.name + " copy")[:255]
    resume.is_default = False
    resume.save()
    messages.success(request, _("Resume duplicated."))
    return redirect(_rl("jobs:employee-resumes"))


@require_POST
@login_required
@user_is_employee
def resume_rename(request, id):
    from django.urls import reverse_lazy as _rl

    resume = get_object_or_404(ResumeCv, id=id, user=request.user)
    name = (request.POST.get("name") or "").strip()
    if name:
        resume.name = name[:255]
        resume.save(update_fields=["name"])
        messages.success(request, _("Resume renamed."))
    return redirect(_rl("jobs:employee-resumes"))


@require_POST
@login_required
@user_is_employee
def resume_set_default(request, id):
    from django.urls import reverse_lazy as _rl

    resume = get_object_or_404(ResumeCv, id=id, user=request.user)
    ResumeCv.objects.filter(user=request.user).update(is_default=False)
    resume.is_default = True
    resume.save(update_fields=["is_default"])
    messages.success(request, _("Default resume updated."))
    return redirect(_rl("jobs:employee-resumes"))

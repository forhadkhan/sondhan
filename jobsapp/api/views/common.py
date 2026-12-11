from rest_framework import viewsets
from rest_framework.generics import ListAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from utils.validation import parse_int

from jobsapp.api.serializers import CompanySerializer, JobSerializer
from jobsapp.models import Company, Job


class JobPagination(PageNumberPagination):
    page_size = 9


class CompanyPagination(PageNumberPagination):
    page_size = 12


class JobViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = JobSerializer
    queryset = (
        Job.objects.live()
        .select_related("company", "user", "category")
        .prefetch_related("tags")
    )
    permission_classes = [AllowAny]
    pagination_class = JobPagination

    def get_queryset(self):
        qs = super().get_queryset()
        company_id = self.request.query_params.get("company")
        if company_id:
            parsed = parse_int(company_id)
            if parsed is None:
                raise ValidationError({"company": "company must be an integer."})
            qs = qs.filter(company_id=parsed)
        category = self.request.query_params.get("category")
        if category:
            if category.isdigit():
                qs = qs.filter(category_id=category)
            else:
                qs = qs.filter(category__slug=category)
        q = self.request.query_params.get("q")
        if q:
            qs = qs.filter(title__icontains=q)
        location = self.request.query_params.get("location")
        if location:
            qs = qs.filter(location__icontains=location)
        qs = self._extra_filters(qs)
        return qs

    def _extra_filters(self, qs):
        params = self.request.query_params
        position = params.get("position") or params.get("q") or ""
        if position:
            from django.db.models import Q

            qs = qs.filter(
                Q(title__icontains=position) | Q(company__name__icontains=position)
                | Q(tags__name__icontains=position) | Q(description__icontains=position)
            ).distinct()
        if params.get("type"):
            qs = qs.filter(type=params.get("type"))
        if params.get("workplace_type") or params.get("workplace"):
            qs = qs.filter(workplace_type=params.get("workplace_type") or params.get("workplace"))
        if params.get("experience_level"):
            qs = qs.filter(experience_level=params.get("experience_level"))
        salary_min = parse_int(params.get("salary_min", ""))
        if salary_min:
            qs = qs.filter(Q(salary_min__gte=salary_min) | Q(salary__gte=salary_min))
        sort = params.get("sort", "")
        if sort == "deadline":
            qs = qs.order_by("application_deadline")
        elif sort == "salary":
            qs = qs.order_by("-salary_max", "-salary_min", "-salary")
        return qs


class CompanyViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CompanySerializer
    queryset = Company.objects.all().order_by("-featured", "-created_at")
    permission_classes = [AllowAny]
    pagination_class = CompanyPagination

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.query_params.get("q")
        if q:
            qs = qs.filter(name__icontains=q)
        industry = self.request.query_params.get("industry")
        if industry:
            qs = qs.filter(industry__icontains=industry)
        featured = self.request.query_params.get("featured")
        if featured in ("1", "true", "True"):
            qs = qs.filter(featured=True)
        return qs


class SearchApiView(ListAPIView):
    serializer_class = JobSerializer
    permission_classes = [AllowAny]
    pagination_class = JobPagination

    def get_queryset(self):
        qs = (
            Job.objects.live()
            .select_related("company", "user", "category")
            .prefetch_related("tags")
        )
        location = self.request.GET.get("location")
        position = self.request.GET.get("position")
        category = self.request.GET.get("category")
        if location:
            qs = qs.filter(location__icontains=location)
        if position:
            from django.db.models import Q

            qs = qs.filter(
                Q(title__icontains=position) | Q(company__name__icontains=position)
                | Q(tags__name__icontains=position) | Q(description__icontains=position)
            ).distinct()
        if category:
            if category.isdigit():
                qs = qs.filter(category_id=category)
            else:
                qs = qs.filter(category__slug=category)
        return qs

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.generics import CreateAPIView, ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from jobsapp.api.permissions import IsEmployee
from jobsapp.api.serializers import AppliedJobSerializer, ApplyJobSerializer
from django.shortcuts import get_object_or_404
from jobsapp.models import Applicant, Favorite, Job
from utils.validation import parse_int


class ApplyJobApiView(CreateAPIView):
    serializer_class = ApplyJobSerializer
    http_method_names = ["post"]
    permission_classes = [IsAuthenticated, IsEmployee]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def create(self, request, *args, **kwargs):
        # Job comes from the URL and must be live, never trusted from the body.
        job = get_object_or_404(Job.objects.live(), id=self.kwargs.get("job_id"))
        data = request.data.copy() if hasattr(request.data, "copy") else dict(request.data)
        data["job"] = job.id
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)


class AppliedJobsAPIView(ListAPIView):
    serializer_class = AppliedJobSerializer
    permission_classes = [IsAuthenticated, IsEmployee]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Job.objects.none()
        applied_jobs_id = list(Applicant.objects.filter(user=self.request.user).values_list("job_id", flat=True))
        return Job.objects.filter(id__in=applied_jobs_id).select_related("company", "category", "user")


@api_view(["GET"])
@permission_classes([IsAuthenticated, IsEmployee])
def already_applied_api_view(request, job_id):
    is_applied = Applicant.objects.filter(user=request.user, job_id=job_id).exists()
    content = {"is_applied": is_applied}
    return Response(content)


@api_view(["POST"])
@permission_classes([IsAuthenticated, IsEmployee])
def favorite_api_view(request):
    job_id = parse_int(request.data.get("job_id"))
    if job_id is None:
        return Response({"detail": "job_id must be an integer."}, status=status.HTTP_400_BAD_REQUEST)
    job = get_object_or_404(Job, id=job_id)
    fav = Favorite.objects.filter(user=request.user, job=job).first()
    if fav and not fav.soft_deleted:
        fav.soft_deleted = True
        fav.save(update_fields=["soft_deleted"])
        return Response({"status": "removed"})
    if fav:
        fav.soft_deleted = False
        fav.save(update_fields=["soft_deleted"])
    else:
        Favorite.objects.create(user=request.user, job=job)
    return Response({"status": "added"})

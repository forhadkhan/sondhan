from django.contrib import admin
from django.contrib.flatpages.admin import FlatPageAdmin
from django.contrib.flatpages.models import FlatPage

# Register your models here.
from jobsapp.models import Applicant, Company, Job, Notification, ReportJob, SavedSearch


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "user",
        "industry",
        "size",
        "featured",
        "created_at",
    ]
    list_filter = ["featured", "industry", "size", "created_at"]
    search_fields = ["name", "industry", "description"]
    date_hierarchy = "created_at"
    readonly_fields = ["created_at", "updated_at"]
    fieldsets = (
        ("Basic Information", {"fields": ("user", "name", "description", "website")}),
        ("Branding", {"fields": ("logo", "tagline", "headquarters", "cover_image", "linkedin_url", "facebook_url")}),
        ("Company Details", {"fields": ("industry", "size", "culture_benefits")}),
        ("Settings", {"fields": ("featured", "is_verified")}),
        ("Timestamps", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = [
        "title",
        "salary",
        "location",
        "type",
        "company",
        "application_deadline",
        "created_at",
        "filled",
        "user",
    ]
    list_filter = ["salary", "application_deadline", "created_at", "user", "filled"]
    date_hierarchy = "created_at"
    search_fields = ["title", "company__name"]


@admin.register(ReportJob)
class ReportJobAdmin(admin.ModelAdmin):
    list_display = ["job", "reason", "user", "created_at"]
    list_filter = ["reason", "created_at"]
    search_fields = ["job__title", "detail"]


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["title", "user", "is_read", "created_at"]


@admin.register(SavedSearch)
class SavedSearchAdmin(admin.ModelAdmin):
    list_display = ["keywords", "location", "user", "category"]


@admin.register(Applicant)
class ApplicantAdmin(admin.ModelAdmin):
    list_display = ["user", "job", "status", "created_at"]
    list_filter = ["status"]

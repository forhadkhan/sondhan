from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from jobsapp.models import Company, Job


class StaticSitemap(Sitemap):
    i18n = True
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return ["jobs:home", "jobs:jobs", "jobs:company-list", "jobs:about-us"]

    def location(self, item):
        return reverse(item)


class JobSitemap(Sitemap):
    changefreq = "daily"
    priority = 0.9

    def items(self):
        return Job.objects.live().select_related("company")

    def location(self, obj):
        return obj.get_absolute_url()

    def lastmod(self, obj):
        return obj.updated_at


class CompanySitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.6

    def items(self):
        return Company.objects.all()

    def location(self, obj):
        return obj.get_absolute_url()

    def lastmod(self, obj):
        return obj.updated_at

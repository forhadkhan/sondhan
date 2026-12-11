from django.urls import re_path
from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.contrib import admin
from django.contrib.flatpages import views as flatpages_views
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path
from django.views.static import serve as serve_static_file
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import permissions

from jobs.sitemaps import Sitemaps, StaticViewSitemap

schema_view = get_schema_view(
    openapi.Info(
        title="Sondhan API",
        default_version="v1",
        description="Sondhan API: skill-first hiring",
        contact=openapi.Contact(email="support@sondhan.test"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

lang_patterns = i18n_patterns(
    path("", include("jobsapp.urls")),
    path("", include("accounts.urls")),
)

# sitemaps = {
#     '': JobViewSitemap
# }

admin.site.site_header = "Sondhan administration"
admin.site.site_title = "Sondhan admin"
admin.site.index_title = "Skill-first hiring"

urlpatterns = lang_patterns + [
    re_path(r"^i18n/", include("django.conf.urls.i18n")),
    path("admin/", admin.site.urls),
    path(
        "api/",
        include(
            [
                path("swagger", schema_view.with_ui("swagger", cache_timeout=0)),
                path("", include("accounts.api.urls")),
                path("", include("jobsapp.api.urls")),
                path("", include("tags.api.urls")),
                path("", include("categories.urls")),
                # path('auth/oauth/', include('rest_framework_social_oauth2.urls'))
            ]
        ),
    ),
    path("social-auth/", include("social_django.urls", namespace="social")),
    # url(r"^(?P<url>.*/)$", flatpages_views.flatpage),
    path("sitemap.xml/", sitemap, {"sitemaps": dict(Sitemaps())}, name="django.contrib.sitemaps.views.sitemap"),
]

# Uploaded files (company logos, avatars) are not part of STATIC_ROOT, so WhiteNoise cannot serve them.
# Map /media/ for every run mode; a larger deployment should point nginx at MEDIA_ROOT instead.
urlpatterns += [
    re_path(r"^media/(?P<path>.*)$", serve_static_file, {"document_root": settings.MEDIA_ROOT}),
]

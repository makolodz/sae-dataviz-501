from django.conf import settings
from django.contrib import admin
from django.urls import URLPattern, URLResolver, include, path

urlpatterns: list[URLPattern | URLResolver] = [
    path("", include("core.urls")),
    path("", include("soins.urls")),
]

# L'admin écrit en base : il n'est exposé qu'en développement, la base de
# l'image publique étant en lecture seule.
if settings.DEBUG:
    urlpatterns.append(path("admin/", admin.site.urls))

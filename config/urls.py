from django.conf import settings
from django.contrib import admin
from django.urls import path
from django_distill import distill_path

from portfolio import views

urlpatterns = [
    distill_path("", views.home, name="home", distill_file="index.html"),
    distill_path("projetos/<slug:slug>/", views.project_detail, name="project",
                 distill_func=views.project_slugs),
    distill_path("404.html", views.not_found_page, name="not_found", distill_file="404.html",
                 distill_status_codes=(404,)),
]

if settings.DEBUG:
    urlpatterns.append(path("admin/", admin.site.urls))

handler404 = "portfolio.views.not_found"

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django_distill import distill_path

from portfolio import editor_views, views

# Páginas do site público: o django-distill gera um HTML para cada uma.
urlpatterns = [
    distill_path("", views.home, name="home", distill_file="index.html"),
    distill_path("projetos/<slug:slug>/", views.project_detail, name="project",
                 distill_func=views.project_slugs),
    distill_path("notas/", views.post_list, name="posts"),
    distill_path("notas/feed.xml", views.LatestPostsFeed(), name="feed", distill_file="notas/feed.xml"),
    distill_path("notas/<slug:slug>/", views.post_detail, name="post", distill_func=views.post_slugs),
    distill_path("404.html", views.not_found_page, name="not_found", distill_file="404.html",
                 distill_status_codes=(404,)),
]

# Editor: só existe localmente ou no servidor do editor, nunca no site estático.
admin.site.site_header = "Editor do portfólio"
admin.site.site_title = "Editor"
admin.site.index_title = "Conteúdo"
admin.site.site_url = "/"
urlpatterns += [
    path("admin/publicar/", editor_views.publish, name="publish"),
    path("admin/", admin.site.urls),
    path("ckeditor5/", include("django_ckeditor_5.urls")),
    path("exportar/conteudo.zip", editor_views.export_bundle, name="export_bundle"),
]
# Imagens enviadas. No PythonAnywhere, /media/ é servido direto pelo servidor web.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = "portfolio.views.not_found"

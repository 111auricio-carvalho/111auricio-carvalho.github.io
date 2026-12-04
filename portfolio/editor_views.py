"""Telas do editor: botão de publicar e o pacote que o GitHub Actions baixa."""

import hmac

from django.conf import settings
from django.contrib import admin, messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_not_required
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET

from .publishing import PublishError, build_bundle, recent_runs, trigger_publish


@staff_member_required
def publish(request):
    if request.method == "POST":
        try:
            trigger_publish(request.POST.get("note", ""))
        except PublishError as e:
            messages.error(request, f"Não foi possível publicar: {e}")
        else:
            messages.success(request, "Publicação iniciada. Em cerca de um minuto o site público estará atualizado.")
        return redirect("publish")

    try:
        runs, runs_error = recent_runs(), None
    except PublishError as e:
        runs, runs_error = [], str(e)
    context = {
        **admin.site.each_context(request),
        "title": "Publicar o site",
        "runs": runs,
        "runs_error": runs_error,
        "configured": bool(settings.GITHUB_PUBLISH_TOKEN),
        "site_url": settings.SITE_URL,
        "repo": settings.GITHUB_REPO,
    }
    return render(request, "admin/publish.html", context)


@login_not_required
@require_GET
def export_bundle(request):
    """Pacote com o conteúdo publicado. Só responde com o token certo."""
    expected = settings.EXPORT_TOKEN
    given = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if not expected or not hmac.compare_digest(given.encode(), expected.encode()):
        raise Http404
    resp = HttpResponse(build_bundle(), content_type="application/zip")
    resp["Content-Disposition"] = 'attachment; filename="conteudo.zip"'
    resp["Cache-Control"] = "no-store"
    return resp

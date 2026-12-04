import io
import json
import zipfile

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.html import escape

from .models import Post, Project, Repository, language_shares
from .publishing import build_bundle, published_objects, serialize


class ContentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("loaddata", str(settings.CONTENT_FIXTURE), verbosity=0)

    def test_home_lists_published_projects(self):
        resp = self.client.get(reverse("home"))
        self.assertEqual(resp.status_code, 200)
        for p in Project.objects.filter(published=True):
            self.assertContains(resp, escape(p.title))

    def test_every_project_page_renders(self):
        for p in Project.objects.filter(published=True):
            resp = self.client.get(reverse("project", args=[p.slug]))
            self.assertEqual(resp.status_code, 200, p.slug)

    def test_private_repos_never_get_a_link(self):
        for repo in Repository.objects.filter(is_private=True):
            for p in repo.projects.filter(published=True):
                resp = self.client.get(reverse("project", args=[p.slug]))
                self.assertNotContains(resp, repo.html_url or f"/{repo.name}\"")

    def test_unpublished_project_is_404(self):
        p = Project.objects.first()
        p.published = False
        p.save()
        resp = self.client.get(reverse("project", args=[p.slug]))
        self.assertEqual(resp.status_code, 404)


class PostTests(TestCase):
    def setUp(self):
        self.live = Post.objects.create(title="Post no ar", slug="no-ar", body="<p>Olá <b>mundo</b></p>",
                                        status=Post.Status.PUBLISHED)
        self.draft = Post.objects.create(title="Rascunho secreto", slug="rascunho", body="<p>ainda não</p>")

    def test_visitor_sees_only_published(self):
        resp = self.client.get(reverse("posts"))
        self.assertContains(resp, "Post no ar")
        self.assertNotContains(resp, "Rascunho secreto")
        self.assertEqual(self.client.get(reverse("post", args=["rascunho"])).status_code, 404)
        self.assertContains(self.client.get(reverse("post", args=["no-ar"])), "<b>mundo</b>", html=False)

    def test_staff_previews_drafts(self):
        self.client.force_login(User.objects.create_superuser("eu", password="x" * 14))
        resp = self.client.get(reverse("post", args=["rascunho"]))
        self.assertContains(resp, "rascunho")
        self.assertContains(resp, "Pré-visualização do editor")

    def test_drafts_never_exported(self):
        data = json.loads(serialize(published_objects()))
        titles = [o["fields"].get("title") for o in data if o["model"] == "portfolio.post"]
        self.assertEqual(titles, ["Post no ar"])

    def test_feed_has_absolute_links(self):
        resp = self.client.get(reverse("feed"))
        self.assertContains(resp, settings.SITE_URL + "/notas/no-ar/")
        self.assertNotContains(resp, "Rascunho secreto")

    def test_reading_time_and_summary(self):
        self.assertEqual(self.live.reading_minutes(), 1)
        self.assertEqual(self.live.summary(), "Olá mundo")


@override_settings(EXPORT_TOKEN="segredo-de-teste")
class ExportTests(TestCase):
    def test_export_requires_token(self):
        url = reverse("export_bundle")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(url, HTTP_AUTHORIZATION="Bearer errado").status_code, 404)
        resp = self.client.get(url, HTTP_AUTHORIZATION="Bearer segredo-de-teste")
        self.assertEqual(resp.status_code, 200)
        names = zipfile.ZipFile(io.BytesIO(resp.content)).namelist()
        self.assertIn("content/portfolio.json", names)

    @override_settings(EXPORT_TOKEN="")
    def test_export_disabled_without_token(self):
        resp = self.client.get(reverse("export_bundle"), HTTP_AUTHORIZATION="Bearer ")
        self.assertEqual(resp.status_code, 404)

    def test_bundle_never_leaves_media_root(self):
        Post.objects.create(title="x", slug="x", status=Post.Status.PUBLISHED,
                            body='<img src="/media/../../config/settings.py">')
        names = zipfile.ZipFile(io.BytesIO(build_bundle())).namelist()
        self.assertFalse(any("settings" in n for n in names))


class EditorModeTests(TestCase):
    """Com EDITOR_MODE, o site inteiro pede login (o público é o GitHub Pages)."""

    @override_settings(MIDDLEWARE=settings.MIDDLEWARE + ["django.contrib.auth.middleware.LoginRequiredMiddleware"],
                       LOGIN_URL="admin:login")
    def test_pages_require_login(self):
        resp = self.client.get(reverse("home"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("admin:login"), resp["Location"])


class LanguageShareTests(TestCase):
    def test_groups_small_languages_and_ignores_noise(self):
        shares = language_shares({"Python": 70, "C": 10, "Go": 5, "Rust": 5, "Java": 5,
                                  "Kotlin": 5, "BibTeX Style": 900})
        names = [s["name"] for s in shares]
        self.assertNotIn("BibTeX Style", names)
        self.assertEqual(names[-1], "Outros")
        self.assertAlmostEqual(sum(s["pct"] for s in shares), 100, delta=0.5)

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils.html import escape

from .models import Project, Repository, language_shares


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


class LanguageShareTests(TestCase):
    def test_groups_small_languages_and_ignores_noise(self):
        shares = language_shares({"Python": 70, "C": 10, "Go": 5, "Rust": 5, "Java": 5,
                                  "Kotlin": 5, "BibTeX Style": 900})
        names = [s["name"] for s in shares]
        self.assertNotIn("BibTeX Style", names)
        self.assertEqual(names[-1], "Outros")
        self.assertAlmostEqual(sum(s["pct"] for s in shares), 100, delta=0.5)

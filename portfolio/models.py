from datetime import date

from django.db import models
from django.urls import reverse
from django.utils.html import strip_tags
from django.utils.text import Truncator
from django_ckeditor_5.fields import CKEditor5Field

# Cores das linguagens (mesma convenção do GitHub/linguist).
LANGUAGE_COLORS = {
    "Python": "#3572A5", "C": "#555555", "C++": "#f34b7d", "TeX": "#3D6117",
    "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "Kotlin": "#A97BFF",
    "Dart": "#00B4AB", "Java": "#b07219", "Go": "#00ADD8", "HTML": "#e34c26",
    "CSS": "#663399", "SystemVerilog": "#DAE1C2", "Verilog": "#b2b7f8",
    "Shell": "#89e051", "PowerShell": "#012456", "Assembly": "#6E4C13",
    "CMake": "#DA3434", "Dockerfile": "#384d54", "Swift": "#F05138",
    "Rust": "#dea584", "MATLAB": "#e16737", "Arduino": "#00878F",
}
OTHER_COLOR = "#9aa3ab"
# Arquivos auxiliares ou detecções erradas do GitHub que não representam o projeto.
IGNORED_LANGUAGES = {
    "BibTeX Style", "Smalltalk", "AGS Script", "Mako", "Handlebars", "Linker Script",
    "Makefile", "Perl", "Ruby", "Objective-C", "Sage", "Processing",
}


def language_shares(byte_counts, limit=5):
    """{'Python': 1200, ...} -> [{'name', 'pct', 'color'}], agrupando o resto em 'Outros'."""
    byte_counts = {k: v for k, v in byte_counts.items() if k not in IGNORED_LANGUAGES}
    total = sum(byte_counts.values())
    if not total:
        return []
    ordered = sorted(byte_counts.items(), key=lambda kv: kv[1], reverse=True)
    shares = [
        {"name": name, "pct": round(100 * size / total, 1),
         "color": LANGUAGE_COLORS.get(name, OTHER_COLOR)}
        for name, size in ordered[:limit]
    ]
    rest = sum(size for _, size in ordered[limit:])
    if rest:
        shares.append({"name": "Outros", "pct": round(100 * rest / total, 1), "color": OTHER_COLOR})
    return [s for s in shares if s["pct"] >= 0.1]


class Profile(models.Model):
    name = models.CharField("nome completo", max_length=120)
    short_name = models.CharField("nome curto (logo)", max_length=40)
    headline = models.CharField("linha de destaque", max_length=160,
                                help_text="Ex.: Engenharia Elétrica · UFT · Palmas, TO")
    intro = models.TextField("apresentação (hero)")
    about = models.TextField("sobre", blank=True)
    location = models.CharField("cidade", max_length=80, blank=True)
    email = models.EmailField("e-mail público", blank=True,
                              help_text="Deixe vazio para não mostrar e-mail no site.")
    github_user = models.CharField("usuário GitHub", max_length=60)
    linkedin_url = models.URLField("LinkedIn", blank=True)
    lattes_url = models.URLField("Currículo Lattes", blank=True)
    cv = models.FileField("currículo (PDF)", upload_to="perfil/", blank=True)
    photo = models.ImageField("foto", upload_to="perfil/", blank=True,
                              help_text="Aparece no centro do mapa de projetos.")
    skills = models.TextField(
        "habilidades", blank=True,
        help_text="Uma categoria por linha: <code>Categoria: item, item, item</code>")
    open_to = models.CharField("aberto a", max_length=200, blank=True,
                               help_text="Frase da seção de contato.")

    class Meta:
        verbose_name = verbose_name_plural = "perfil"

    def __str__(self):
        return self.name

    @property
    def initials(self):
        parts = (self.short_name or self.name).split()
        return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()

    @property
    def github_url(self):
        return f"https://github.com/{self.github_user}"

    def skill_groups(self):
        groups = []
        for line in self.skills.splitlines():
            if ":" in line:
                title, items = line.split(":", 1)
                groups.append({"title": title.strip(),
                               "items": [i.strip() for i in items.split(",") if i.strip()]})
        return groups


class Repository(models.Model):
    """Metadados de um repositório do GitHub (nunca o código)."""

    name = models.CharField("nome", max_length=120, unique=True)
    description = models.TextField("descrição", blank=True)
    is_private = models.BooleanField("privado", default=True)
    html_url = models.URLField(blank=True)
    homepage = models.URLField(blank=True)
    primary_language = models.CharField(max_length=60, blank=True)
    languages = models.JSONField("bytes por linguagem", default=dict, blank=True)
    topics = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)
    pushed_at = models.DateTimeField(null=True, blank=True)
    synced_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "repositório"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({'privado' if self.is_private else 'público'})"

    def language_shares(self):
        return language_shares(self.languages)


class Project(models.Model):
    class Status(models.TextChoices):
        LIVE = "live", "Em uso"
        DEV = "dev", "Em desenvolvimento"
        DONE = "done", "Concluído"
        ACADEMIC = "academic", "Trabalho acadêmico"
        PAUSED = "paused", "Pausado"

    class Category(models.TextChoices):
        IOT = "iot", "IoT & Telemetria"
        SOFTWARE = "software", "Software"
        EMBEDDED = "embedded", "Embarcados & Robótica"
        POWER = "power", "Sistemas Elétricos"
        TELECOM = "telecom", "Telecomunicações"
        RESEARCH = "research", "Pesquisa"

    title = models.CharField("título", max_length=120)
    slug = models.SlugField(unique=True)
    tagline = models.CharField("subtítulo", max_length=200)
    summary = models.TextField("resumo", help_text="Texto curto que aparece na página inicial.")
    body = CKEditor5Field("texto completo", blank=True, config_name="default",
                          help_text="Página do projeto. Se ficar vazio, mostra o resumo.")
    highlights = models.TextField("destaques", blank=True, help_text="Um por linha.")
    role = models.CharField("papel", max_length=160, blank=True)
    period = models.CharField("período", max_length=60, blank=True)
    context = models.CharField("contexto", max_length=160, blank=True,
                               help_text="Disciplina, laboratório, órgão…")
    stack = models.CharField("tecnologias", max_length=400, blank=True,
                             help_text="Separadas por vírgula.")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DEV)
    category = models.CharField("categoria", max_length=12, choices=Category.choices)
    featured = models.BooleanField("destaque", default=False)
    order = models.PositiveIntegerField("ordem", default=100)
    published = models.BooleanField("publicado", default=True)
    repositories = models.ManyToManyField(Repository, blank=True, related_name="projects",
                                          verbose_name="repositórios")
    demo_url = models.URLField("site / demo", blank=True)
    download_url = models.URLField("download", blank=True)
    cover = models.ImageField("capa", upload_to="projetos/", blank=True)

    class Meta:
        verbose_name = "projeto"
        ordering = ["order", "title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("project", args=[self.slug])

    @property
    def is_visible(self):
        return self.published

    def slides(self):
        """Capa e fotos da galeria, na ordem, para o carrossel."""
        items = []
        if self.cover:
            items.append({"url": self.cover.url, "caption": self.title})
        for img in self.images.all():
            if not (self.cover and img.image.name == self.cover.name):
                items.append({"url": img.image.url, "caption": img.caption})
        return items

    def highlights_list(self):
        return [h.strip() for h in self.highlights.splitlines() if h.strip()]

    def stack_list(self):
        return [s.strip() for s in self.stack.split(",") if s.strip()]

    def repos(self):
        return list(self.repositories.all())

    def public_repos(self):
        return [r for r in self.repos() if not r.is_private]

    def private_count(self):
        return sum(1 for r in self.repos() if r.is_private)

    def language_shares(self):
        merged = {}
        for repo in self.repos():
            for lang, size in repo.languages.items():
                merged[lang] = merged.get(lang, 0) + size
        return language_shares(merged)


class ProjectImage(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="images",
                                verbose_name="projeto")
    image = models.ImageField("imagem", upload_to="projetos/galeria/")
    caption = models.CharField("legenda", max_length=200, blank=True)
    order = models.PositiveIntegerField("ordem", default=0)

    class Meta:
        verbose_name = "imagem da galeria"
        verbose_name_plural = "galeria"
        ordering = ["order", "id"]

    def __str__(self):
        return self.caption or self.image.name


class Post(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Rascunho"
        PUBLISHED = "published", "Publicado"

    title = models.CharField("título", max_length=160)
    slug = models.SlugField("endereço", unique=True, max_length=120,
                            help_text="Parte final do link: /notas/<b>este-texto</b>/")
    excerpt = models.TextField("resumo", blank=True,
                               help_text="Uma ou duas frases para a lista de posts. Se ficar vazio, usa o começo do texto.")
    cover = models.ImageField("capa", upload_to="posts/", blank=True)
    cover_caption = models.CharField("legenda da capa", max_length=200, blank=True)
    body = CKEditor5Field("texto", config_name="default")
    tags = models.CharField("tags", max_length=200, blank=True, help_text="Separadas por vírgula.")
    projects = models.ManyToManyField(Project, blank=True, related_name="posts",
                                      verbose_name="projetos relacionados")
    status = models.CharField("situação", max_length=10, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateField("data", default=date.today)
    updated_at = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        verbose_name = "post"
        ordering = ["-published_at", "-id"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("post", args=[self.slug])

    @property
    def is_visible(self):
        return self.status == self.Status.PUBLISHED

    def tag_list(self):
        return [t.strip() for t in self.tags.split(",") if t.strip()]

    def plain_text(self):
        return " ".join(strip_tags(self.body).split())

    def summary(self):
        return self.excerpt or Truncator(self.plain_text()).words(40)

    def reading_minutes(self):
        return max(1, round(len(self.plain_text().split()) / 200))


class TimelineEntry(models.Model):
    class Kind(models.TextChoices):
        EDUCATION = "edu", "Formação"
        WORK = "work", "Experiência"
        AWARD = "award", "Prêmio / destaque"

    kind = models.CharField("tipo", max_length=8, choices=Kind.choices)
    title = models.CharField("título", max_length=160)
    org = models.CharField("instituição", max_length=160, blank=True)
    period = models.CharField("período", max_length=60, blank=True)
    description = models.TextField("descrição", blank=True)
    order = models.PositiveIntegerField("ordem", default=100)

    class Meta:
        verbose_name = "item da linha do tempo"
        verbose_name_plural = "linha do tempo"
        ordering = ["order"]

    def __str__(self):
        return self.title

from django.contrib import admin, messages
from django.utils.html import format_html

from .github_sync import SyncError, sync
from .models import Post, Profile, Project, ProjectImage, Repository, TimelineEntry


def thumb(file, size=64):
    if not file:
        return "—"
    return format_html('<img src="{}" style="height:{}px;width:auto;border-radius:3px;border:1px solid #ddd">',
                       file.url, size)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    readonly_fields = ("photo_preview",)
    fieldsets = (
        (None, {"fields": ("name", "short_name", "headline", "intro", "about", "location")}),
        ("Foto e currículo", {"fields": ("photo", "photo_preview", "cv")}),
        ("Contato", {"fields": ("email", "github_user", "linkedin_url", "lattes_url", "open_to")}),
        ("Habilidades", {"fields": ("skills",)}),
    )

    @admin.display(description="prévia")
    def photo_preview(self, obj):
        return thumb(obj.photo, 120)

    def has_add_permission(self, request):
        return not Profile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


class ProjectImageInline(admin.TabularInline):
    model = ProjectImage
    extra = 1
    fields = ("preview", "image", "caption", "order")
    readonly_fields = ("preview",)

    @admin.display(description="")
    def preview(self, obj):
        return thumb(obj.image)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("cover_thumb", "title", "category", "status", "featured", "published", "order")
    list_display_links = ("cover_thumb", "title")
    list_editable = ("featured", "published", "order")
    list_filter = ("published", "featured", "category", "status")
    search_fields = ("title", "tagline", "summary", "body", "stack")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("repositories",)
    readonly_fields = ("cover_preview",)
    inlines = [ProjectImageInline]
    fieldsets = (
        (None, {"fields": ("title", "slug", "tagline", "cover", "cover_preview", "summary")}),
        ("Página do projeto", {"fields": ("body", "highlights")}),
        ("Ficha técnica", {"fields": ("category", "status", "role", "period", "context", "stack")}),
        ("Links", {"fields": ("repositories", "demo_url", "download_url")}),
        ("Exibição", {"fields": ("published", "featured", "order"),
                      "description": "Desmarque “publicado” para esconder o projeto do site."}),
    )

    @admin.display(description="capa")
    def cover_thumb(self, obj):
        return thumb(obj.cover, 40)

    @admin.display(description="prévia")
    def cover_preview(self, obj):
        return thumb(obj.cover, 160)


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("cover_thumb", "title", "status", "published_at", "updated_at")
    list_display_links = ("cover_thumb", "title")
    list_filter = ("status", "published_at")
    search_fields = ("title", "excerpt", "body", "tags")
    prepopulated_fields = {"slug": ("title",)}
    date_hierarchy = "published_at"
    filter_horizontal = ("projects",)
    readonly_fields = ("cover_preview",)
    actions = ["make_published", "make_draft"]
    fieldsets = (
        (None, {"fields": ("title", "slug", "status", "published_at")}),
        ("Capa", {"fields": ("cover", "cover_preview", "cover_caption")}),
        ("Texto", {"fields": ("body", "excerpt")}),
        ("Organização", {"fields": ("tags", "projects")}),
    )

    @admin.display(description="capa")
    def cover_thumb(self, obj):
        return thumb(obj.cover, 40)

    @admin.display(description="prévia")
    def cover_preview(self, obj):
        return thumb(obj.cover, 160)

    @admin.action(description="Marcar como publicado")
    def make_published(self, request, queryset):
        n = queryset.update(status=Post.Status.PUBLISHED)
        self.message_user(request, f"{n} post(s) marcados como publicados. Use “Publicar o site” para enviar.")

    @admin.action(description="Voltar para rascunho")
    def make_draft(self, request, queryset):
        n = queryset.update(status=Post.Status.DRAFT)
        self.message_user(request, f"{n} post(s) voltaram para rascunho.")


@admin.register(Repository)
class RepositoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_private", "primary_language", "pushed_at", "synced_at")
    list_filter = ("is_private", "primary_language")
    search_fields = ("name", "description")
    readonly_fields = ("description", "is_private", "html_url", "homepage", "primary_language",
                       "languages", "topics", "created_at", "pushed_at", "synced_at")
    actions = ["refresh"]

    def get_fields(self, request, obj=None):
        # Para cadastrar, basta o nome: o resto vem do GitHub ao salvar.
        return ("name",) if obj is None else ("name", *self.readonly_fields)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        try:
            sync([obj.name])
        except SyncError as e:
            messages.warning(request, f"Salvo, mas não consegui ler o GitHub: {e}")

    @admin.action(description="Atualizar dados do GitHub")
    def refresh(self, request, queryset):
        try:
            results = sync(list(queryset.values_list("name", flat=True)))
        except SyncError as e:
            self.message_user(request, str(e), level=messages.ERROR)
        else:
            self.message_user(request, f"{len(results)} repositório(s) atualizados.")


@admin.register(TimelineEntry)
class TimelineEntryAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "org", "period", "order")
    list_editable = ("order",)
    list_filter = ("kind",)

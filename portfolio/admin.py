from django.contrib import admin

from .models import Profile, Project, Repository, TimelineEntry


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not Profile.objects.exists()


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "status", "featured", "published", "order")
    list_editable = ("featured", "published", "order")
    list_filter = ("category", "status", "featured", "published")
    search_fields = ("title", "tagline", "summary", "stack")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("repositories",)
    fieldsets = (
        (None, {"fields": ("title", "slug", "tagline", "summary", "highlights")}),
        ("Ficha técnica", {"fields": ("category", "status", "role", "period", "context", "stack")}),
        ("Links e mídia", {"fields": ("repositories", "demo_url", "download_url", "cover", "gallery")}),
        ("Exibição", {"fields": ("featured", "published", "order")}),
    )


@admin.register(Repository)
class RepositoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_private", "primary_language", "pushed_at", "synced_at")
    list_filter = ("is_private", "primary_language")
    search_fields = ("name", "description")
    readonly_fields = ("languages", "topics", "created_at", "pushed_at", "synced_at")


@admin.register(TimelineEntry)
class TimelineEntryAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "org", "period", "order")
    list_editable = ("order",)
    list_filter = ("kind",)

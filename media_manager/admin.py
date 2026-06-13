from django.contrib import admin
from .models import GitHubProfile


@admin.register(GitHubProfile)
class GitHubProfileAdmin(admin.ModelAdmin):
    list_display = ('login', 'github_id', 'updated_at')
    search_fields = ('login', 'github_id')
    readonly_fields = ('updated_at',)

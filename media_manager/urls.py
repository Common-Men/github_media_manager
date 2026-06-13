from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('explorer/', views.explorer_view, name='explorer'),
    path('settings/', views.settings_view, name='settings'),
    path('auth/login/', views.github_login, name='github_login'),
    path('auth/callback/', views.github_callback, name='github_callback'),
    path('auth/logout/', views.logout_view, name='logout'),
    path('api/auth/status/', views.api_auth_status, name='api_auth_status'),
    path('api/repos/', views.api_repos, name='api_repos'),
    path('api/repository/scan/', views.api_repository_scan, name='api_repository_scan'),
    path('api/images/', views.api_images, name='api_images'),
    path('api/audio/', views.api_audio, name='api_audio'),
    path('api/quotes/', views.api_quotes, name='api_quotes'),
    path('api/upload/', views.api_upload, name='api_upload'),
    path('api/delete/', views.api_delete, name='api_delete'),
    path('api/settings/clear-cache/', views.api_clear_cache, name='api_clear_cache'),
]

import base64
import json
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.contrib import auth
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .models import GitHubProfile
from .services.github_service import GitHubAPI
from .services.media_service import MediaService


def get_profile(request):
    if not request.user.is_authenticated:
        return None
    return getattr(request.user, 'github_profile', None)


def get_github_api(request):
    profile = get_profile(request)
    if not profile:
        return None
    token = profile.get_token()
    if not token:
        return None
    return GitHubAPI(token)


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'login.html')


def github_login(request):
    state = auth.get_random_string(32)
    request.session['oauth_state'] = state
    params = {
        'client_id': settings.GITHUB_CLIENT_ID,
        'redirect_uri': f'{request.scheme}://{request.get_host()}{reverse("github_callback")}',
        'scope': 'repo read:user user:email',
        'state': state,
        'allow_signup': 'true',
    }
    github_auth_url = f'https://github.com/login/oauth/authorize?{urlencode(params)}'
    return redirect(github_auth_url)


def github_callback(request):
    code = request.GET.get('code')
    state = request.GET.get('state')
    saved_state = request.session.pop('oauth_state', None)
    if not code or state != saved_state:
        return HttpResponseBadRequest('Invalid OAuth state.')

    token_resp = requests.post(
        'https://github.com/login/oauth/access_token',
        headers={'Accept': 'application/json'},
        data={
            'client_id': settings.GITHUB_CLIENT_ID,
            'client_secret': settings.GITHUB_CLIENT_SECRET,
            'code': code,
            'redirect_uri': f'{request.scheme}://{request.get_host()}{reverse("github_callback")}',
            'state': state,
        },
        timeout=15,
    )
    token_data = token_resp.json()
    access_token = token_data.get('access_token')
    if not access_token:
        return HttpResponseBadRequest('Unable to retrieve GitHub access token.')

    user_resp = requests.get(
        'https://api.github.com/user',
        headers={'Authorization': f'token {access_token}', 'Accept': 'application/json'},
        timeout=15,
    )
    profile_data = user_resp.json()
    github_id = profile_data.get('id')
    login_name = profile_data.get('login')
    if not github_id or not login_name:
        return HttpResponseBadRequest('Unable to identify GitHub user.')

    user, _ = User.objects.get_or_create(username=login_name)
    user.email = profile_data.get('email') or user.email
    user.first_name = profile_data.get('name') or user.first_name
    user.save()

    github_profile, _ = GitHubProfile.objects.get_or_create(user=user, defaults={
        'github_id': github_id,
        'login': login_name,
    })
    github_profile.github_id = github_id
    github_profile.login = login_name
    github_profile.set_token(access_token)
    github_profile.save()

    user.backend = 'django.contrib.auth.backends.ModelBackend'
    login(request, user)
    return redirect('dashboard')


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
@require_GET
def dashboard_view(request):
    return render(request, 'dashboard.html')


@login_required
@require_GET
def explorer_view(request):
    return render(request, 'explorer.html')


@login_required
@require_GET
def settings_view(request):
    return render(request, 'settings.html')


def json_error(message, status=400):
    return JsonResponse({'error': message}, status=status)


@login_required
@require_GET
def api_auth_status(request):
    profile = get_profile(request)
    return JsonResponse({
        'authenticated': True,
        'user': request.user.username,
        'github_login': profile.login if profile else None,
    })


@login_required
@require_GET
def api_repos(request):
    api = get_github_api(request)
    if not api:
        return json_error('GitHub API unavailable.', 403)

    search = request.GET.get('search', '').lower()
    visibility = request.GET.get('visibility', 'all').lower()
    sort_key = request.GET.get('sort', 'updated')

    repos = api.get_user_repos()
    filtered = []
    for repo in repos:
        if visibility == 'public' and repo['private']:
            continue
        if visibility == 'private' and not repo['private']:
            continue
        if search and search not in repo['name'].lower() and search not in repo.get('description', '').lower():
            continue
        filtered.append(repo)

    if sort_key == 'name':
        filtered.sort(key=lambda item: item['name'].lower())
    elif sort_key == 'created':
        filtered.sort(key=lambda item: item['created_at'], reverse=True)
    else:
        filtered.sort(key=lambda item: item['updated_at'], reverse=True)

    return JsonResponse({'repos': filtered})


@login_required
@require_GET
def api_repository_scan(request):
    api = get_github_api(request)
    if not api:
        return json_error('GitHub API unavailable.', 403)
    full_name = request.GET.get('repo_full_name')
    branch = request.GET.get('branch')
    if not full_name:
        return json_error('Repository full name is required.')
    try:
        scan = MediaService(api).scan_repository(full_name, branch)
        return JsonResponse(scan)
    except Exception as exc:
        return json_error(str(exc), 500)


@login_required
@require_GET
def api_images(request):
    api = get_github_api(request)
    if not api:
        return json_error('GitHub API unavailable.', 403)
    full_name = request.GET.get('repo_full_name')
    branch = request.GET.get('branch')
    if not full_name:
        return json_error('Repository full name is required.')
    items = MediaService(api).scan_repository(full_name, branch).get('images', [])
    return JsonResponse({'images': items})


@login_required
@require_GET
def api_audio(request):
    api = get_github_api(request)
    if not api:
        return json_error('GitHub API unavailable.', 403)
    full_name = request.GET.get('repo_full_name')
    branch = request.GET.get('branch')
    if not full_name:
        return json_error('Repository full name is required.')
    items = MediaService(api).scan_repository(full_name, branch).get('audio', [])
    return JsonResponse({'audio': items})


@login_required
@require_http_methods(['GET', 'POST'])
def api_quotes(request):
    api = get_github_api(request)
    if not api:
        return json_error('GitHub API unavailable.', 403)
    if request.method == 'POST':
        payload = json.loads(request.body.decode('utf-8'))
        full_name = payload.get('repo_full_name')
        branch = payload.get('branch')
        path = payload.get('path')
    else:
        full_name = request.GET.get('repo_full_name')
        branch = request.GET.get('branch')
        path = request.GET.get('path')
    if not full_name or not path:
        return json_error('Repository and quote file path are required.')
    try:
        if request.method == 'POST':
            payload = payload if isinstance(payload, dict) else json.loads(request.body.decode('utf-8'))
            quotes = payload.get('quotes', [])
            if not isinstance(quotes, list):
                return json_error('Quotes payload must be a list.')
            rendered = MediaService(api).render_quotes_file(quotes, path)
            content_base64 = base64.b64encode(rendered.encode('utf-8')).decode('utf-8')
            api.create_or_update_file(
                repo_full_name=full_name,
                path=path,
                content_base64=content_base64,
                branch=branch,
                message=f'Updated quotes in {path}',
            )
            return JsonResponse({'success': True, 'quotes': quotes})
        content = api.get_file_content(full_name, path, branch)
        quotes = MediaService(api).parse_quotes_file(content, path)
        return JsonResponse({'quotes': quotes, 'file_path': path})
    except Exception as exc:
        return json_error(str(exc), 500)


@login_required
@require_POST
def api_upload(request):
    api = get_github_api(request)
    if not api:
        return json_error('GitHub API unavailable.', 403)
    repo = request.POST.get('repo_full_name')
    branch = request.POST.get('branch')
    target_path = request.POST.get('target_path')
    if not repo or not target_path:
        return json_error('Repository and target path are required.')
    upload_file = request.FILES.get('file')
    if not upload_file:
        return json_error('No file uploaded.')

    try:
        content = base64.b64encode(upload_file.read()).decode('utf-8')
        response = api.create_or_update_file(
            repo_full_name=repo,
            path=target_path,
            content_base64=content,
            branch=branch,
            message=f'Added {upload_file.name}',
        )
        return JsonResponse({'success': True, 'result': response})
    except Exception as exc:
        return json_error(str(exc), 500)


@login_required
@require_POST
def api_delete(request):
    api = get_github_api(request)
    if not api:
        return json_error('GitHub API unavailable.', 403)
    repo = request.POST.get('repo_full_name')
    path = request.POST.get('path')
    branch = request.POST.get('branch')
    if not repo or not path:
        return json_error('Repository and path are required.')
    try:
        response = api.delete_file(repo, path, branch, f'Deleted {path}')
        return JsonResponse({'success': True, 'result': response})
    except Exception as exc:
        return json_error(str(exc), 500)


@login_required
@require_POST
def api_clear_cache(request):
    request.session.pop('repo_scan_cache', None)
    return JsonResponse({'success': True})

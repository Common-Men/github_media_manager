import base64
import json
import requests
from django.conf import settings


class GitHubAPI:
    API_BASE = 'https://api.github.com'

    def __init__(self, token):
        self.token = token
        self.headers = {
            'Authorization': f'token {self.token}',
            'Accept': 'application/vnd.github.v3+json',
            'User-Agent': 'GitHub Media Manager',
        }

    def _request(self, method, endpoint, **kwargs):
        url = f'{self.API_BASE}{endpoint}'
        response = requests.request(method, url, headers=self.headers, timeout=15, **kwargs)
        if response.status_code >= 400:
            raise RuntimeError(f'GitHub API error {response.status_code}: {response.text}')
        return response.json()

    def get_user_repos(self):
        repos = []
        page = 1
        while True:
            response = self._request('GET', '/user/repos', params={'per_page': 100, 'page': page})
            if not response:
                break
            repos.extend(response)
            if len(response) < 100:
                break
            page += 1
        return [self._sanitize_repo(repo) for repo in repos]

    def _sanitize_repo(self, repo):
        return {
            'id': repo.get('id'),
            'name': repo.get('name'),
            'full_name': repo.get('full_name'),
            'private': repo.get('private'),
            'description': repo.get('description') or '',
            'updated_at': repo.get('updated_at'),
            'created_at': repo.get('created_at'),
            'default_branch': repo.get('default_branch'),
            'html_url': repo.get('html_url'),
        }

    def get_repo_tree(self, repo_full_name, branch=None):
        if not branch:
            repo = self._request('GET', f'/repos/{repo_full_name}')
            branch = repo.get('default_branch')
        tree = self._request('GET', f'/repos/{repo_full_name}/git/trees/{branch}', params={'recursive': '1'})
        return tree.get('tree', []), branch

    def get_file_content(self, repo_full_name, path, branch=None):
        params = {'ref': branch} if branch else {}
        file_data = self._request('GET', f'/repos/{repo_full_name}/contents/{path}', params=params)
        if file_data.get('encoding') == 'base64':
            return base64.b64decode(file_data['content']).decode('utf-8', errors='replace')
        return file_data.get('content', '')

    def get_file_sha(self, repo_full_name, path, branch=None):
        params = {'ref': branch} if branch else {}
        file_data = self._request('GET', f'/repos/{repo_full_name}/contents/{path}', params=params)
        return file_data.get('sha')

    def create_or_update_file(self, repo_full_name, path, content_base64, branch=None, message='Updated file'):
        payload = {
            'message': message,
            'content': content_base64,
        }
        if branch:
            payload['branch'] = branch
        try:
            sha = self.get_file_sha(repo_full_name, path, branch)
            if sha:
                payload['sha'] = sha
        except RuntimeError:
            pass
        return self._request('PUT', f'/repos/{repo_full_name}/contents/{path}', json=payload)

    def delete_file(self, repo_full_name, path, branch=None, message='Deleted file'):
        sha = self.get_file_sha(repo_full_name, path, branch)
        payload = {'message': message, 'sha': sha}
        if branch:
            payload['branch'] = branch
        return self._request('DELETE', f'/repos/{repo_full_name}/contents/{path}', json=payload)

    def get_raw_url(self, repo_full_name, path, branch):
        return f'https://raw.githubusercontent.com/{repo_full_name}/{branch}/{path}'

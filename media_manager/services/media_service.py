import csv
import io
import json
from .github_service import GitHubAPI

IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp', 'svg'}
AUDIO_EXTENSIONS = {'mp3', 'wav', 'ogg', 'm4a', 'aac'}
QUOTE_EXTENSIONS = {'json', 'txt', 'csv'}
IGNORED_FOLDERS = {'node_modules', '.git', 'dist', 'build', '__pycache__'}
IGNORED_FILES = {'package.json', 'package-lock.json', 'yarn.lock', 'README.md', 'README', 'readme.md', '.DS_Store'}


class MediaService:
    def __init__(self, github_api: GitHubAPI):
        self.github_api = github_api

    def scan_repository(self, repo_full_name, branch=None):
        tree, branch = self.github_api.get_repo_tree(repo_full_name, branch)
        items = {'images': [], 'audio': [], 'quotes': [], 'files': []}
        for node in tree:
            if node.get('type') != 'blob':
                continue
            path = node.get('path')
            if not path or self._should_ignore(path):
                continue
            ext = self._extract_extension(path)
            if ext in IMAGE_EXTENSIONS:
                items['images'].append(self._build_file_item(repo_full_name, path, branch, node))
            elif ext in AUDIO_EXTENSIONS:
                items['audio'].append(self._build_file_item(repo_full_name, path, branch, node))
            elif ext in QUOTE_EXTENSIONS:
                items['quotes'].append(self._build_file_item(repo_full_name, path, branch, node))
            else:
                items['files'].append(self._build_file_item(repo_full_name, path, branch, node))
        return {'branch': branch, **items}

    def _build_file_item(self, repo_full_name, path, branch, node):
        size_kb = round(node.get('size', 0) / 1024, 1)
        return {
            'path': path,
            'name': path.split('/')[-1],
            'size_kb': size_kb,
            'url': self.github_api.get_raw_url(repo_full_name, path, branch),
            'sha': node.get('sha'),
            'type': self._extract_extension(path),
        }

    def _should_ignore(self, path):
        lowered = path.lower()
        for ignored in IGNORED_FOLDERS:
            if f'/{ignored}/' in lowered or lowered.startswith(f'{ignored}/'):
                return True
        if any(lowered.endswith(ignored) for ignored in IGNORED_FILES):
            return True
        return False

    def _extract_extension(self, path):
        return path.rsplit('.', 1)[-1].lower() if '.' in path else ''

    def parse_quotes_file(self, contents, path):
        ext = self._extract_extension(path)
        if ext == 'json':
            try:
                return json.loads(contents)
            except json.JSONDecodeError:
                return []
        if ext == 'csv':
            reader = csv.DictReader(io.StringIO(contents))
            return [row for row in reader]
        return [{'quote': line.strip()} for line in contents.splitlines() if line.strip()]

    def render_quotes_file(self, quotes, path):
        ext = self._extract_extension(path)
        if ext == 'json':
            return json.dumps(quotes, indent=2)
        if ext == 'csv':
            if not quotes:
                return ''
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=list(quotes[0].keys()))
            writer.writeheader()
            writer.writerows(quotes)
            return output.getvalue()
        return '\n'.join(item.get('quote', '') for item in quotes)

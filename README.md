# GitHub Media Manager

GitHub Media Manager is a production-ready Progressive Web App built with Django, HTML5, CSS3, and JavaScript. It allows users to manage images, audio, quotes, JSON, and text files directly inside GitHub repositories without opening GitHub.

## Features

- GitHub OAuth authentication
- Repository dashboard with search, filter, and sort
- Recursive repository scanning for media and quote files
- Image and audio browsing, preview, upload, and download support
- Quotes manager with JSON/TXT/CSV support and inline editing
- PWA installability with offline caching
- Dark mode and responsive mobile-first layout
- GitHub file operations: read, create, update, delete, commit with messages
- Docker-ready deployment

## Quick Start

1. Copy `.env.example` to `.env` and configure your GitHub OAuth app values.
2. Install dependencies:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

3. Run migrations:

```bash
python manage.py migrate
```

4. Start the development server:

```bash
python manage.py runserver
```

5. Open http://localhost:8000

## Environment Variables

Create a `.env` file with:

```env
DJANGO_SECRET_KEY=your-django-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
GITHUB_CLIENT_ID=your-github-client-id
GITHUB_CLIENT_SECRET=your-github-client-secret
BASE_DOMAIN=http://localhost:8000
```

## Docker

Build and run with Docker:

```bash
docker build -t github-media-manager .
docker run -p 8000:8000 --env-file .env github-media-manager
```

Or use Compose:

```bash
docker-compose up --build
```

## Deployment

### Render
- Create a new web service
- Use Docker deploy
- Provide `.env` values in the dashboard
- Set the port to `8000`

### Railway
- Connect the repo
- Use the Dockerfile
- Set environment variables in Railway settings

### Ubuntu VPS
- Clone the repo
- Install Python dependencies
- Configure `.env`
- Use Gunicorn and a reverse proxy like Nginx

## Project Structure

- `github_media_manager/` - Django project settings and WSGI
- `media_manager/` - main app, models, views, templates, services
- `media_manager/static/` - CSS, JS, PWA files
- `media_manager/templates/` - application pages
- `Dockerfile` - Docker image build instructions
- `docker-compose.yml` - local Docker development
- `requirements.txt` - Python dependencies

## Notes

- The app stores GitHub access tokens encrypted in the database.
- Tokens never leak to the browser.
- Service worker caches static assets and API responses where possible.

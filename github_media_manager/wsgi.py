import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'github_media_manager.settings')
application = get_wsgi_application()

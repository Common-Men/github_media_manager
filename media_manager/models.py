from django.contrib.auth.models import User
from django.core import signing
from django.db import models


class GitHubProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='github_profile')
    github_id = models.PositiveBigIntegerField(unique=True)
    login = models.CharField(max_length=255)
    access_token = models.TextField()
    updated_at = models.DateTimeField(auto_now=True)

    def set_token(self, raw_token):
        self.access_token = signing.dumps(raw_token)

    def get_token(self):
        try:
            return signing.loads(self.access_token)
        except signing.BadSignature:
            return None

    def __str__(self):
        return self.login

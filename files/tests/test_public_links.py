from django.contrib.sites.models import Site
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings

from files.methods import notify_user_on_comment
from files.models import Media
from files.tests.test_access_control import GIF
from files.tests.user_utils import create_account

HOST = "http://portal.example"


@override_settings(SSL_FRONTEND_HOST=HOST, FRONTEND_HOST=HOST, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class PublicLinksTests(TestCase):
    fixtures = ["fixtures/categories.json", "fixtures/encoding_profiles.json"]

    def setUp(self):
        Site.objects.update_or_create(id=1, defaults={"domain": "portal.example", "name": "Portal"})
        Site.objects.clear_cache()
        self.addCleanup(Site.objects.clear_cache)
        self.user = create_account(username="autor", email="autor@example.com")
        self.media = Media.objects.create(user=self.user, title="qa", state="public", media_file=SimpleUploadedFile("a.gif", GIF, content_type="image/gif"))
        Media.objects.filter(pk=self.media.pk).update(listable=True)

    def test_rss_links_use_the_public_address(self):
        client = Client()
        client.force_login(self.user)
        for url in ("/rss/", "/rss/search?q="):
            body = client.get(url).content.decode()
            self.assertIn(f"<link>{HOST}/view?m={self.media.friendly_token}</link>", body)
            self.assertIn(f'url="{HOST}/view?m={self.media.friendly_token}"', body)
            self.assertNotIn(f"{HOST}//", body)

    def test_comment_email_uses_the_public_address(self):
        mail.outbox = []
        notify_user_on_comment(self.media.friendly_token)
        self.assertIn(f"{HOST}/view?m={self.media.friendly_token}", mail.outbox[0].body)

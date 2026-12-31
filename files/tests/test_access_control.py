import json

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from unittest.mock import patch

from files.models import Ads, Language, Media
from files.tests.user_utils import create_account
from users.models import User

GIF = (
    b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04"
    b"\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
)


class AccessTestCase(TestCase):
    fixtures = ["fixtures/categories.json", "fixtures/encoding_profiles.json"]

    def setUp(self):
        self.admin = create_account(username="jefe", email="jefe@example.com", is_superuser=True)
        self.manager = create_account(username="manager", email="manager@example.com", is_manager=True)
        self.editor = create_account(username="editor", email="editor@example.com", is_editor=True)
        self.user = create_account(username="comun", email="comun@example.com")
        self.media = Media.objects.create(user=self.manager, title="x", state="private", media_file=SimpleUploadedFile("ñandú.gif", GIF, content_type="image/gif"))

    def client_for(self, user):
        client = Client()
        if user:
            client.force_login(user)
        return client


@override_settings(GLOBAL_LOGIN_REQUIRED=True)
class MediaAuthTests(AccessTestCase):
    def status(self, user, path):
        # nginx entrega la ruta como bytes UTF-8, que WSGI expone como latin-1
        return self.client_for(user).get("/_media_auth", MEDIA_AUTH_PATH=f"/media/{path}".encode().decode("latin-1")).status_code

    def test_private_file_only_for_owner_and_editors(self):
        path = self.media.media_file.name
        self.assertEqual([self.status(u, path) for u in (None, self.user, self.manager, self.editor, self.admin)], [403, 403, 204, 204, 204])

    def test_public_file_follows_the_subscription_rule(self):
        Media.objects.filter(pk=self.media.pk).update(state="public")
        path = self.media.media_file.name
        self.assertEqual(self.status(None, path), 403)
        self.assertEqual(self.status(self.user, path), 403)
        with patch("files.views._user_has_media_access", return_value=True):
            self.assertEqual(self.status(self.user, path), 204)

    def test_hls_folder_uses_the_media_rule(self):
        with self.settings(HLS_DIR="/m/hls/"):
            Media.objects.filter(pk=self.media.pk).update(hls_file="/m/hls/abc/master.m3u8")
            self.assertEqual(self.status(self.user, "hls/abc/media-1/x.ts"), 403)
            Media.objects.filter(pk=self.media.pk).update(state="public")
            with patch("files.views._user_has_media_access", return_value=True):
                self.assertEqual(self.status(self.user, "hls/abc/media-1/x.ts"), 204)

    def test_unknown_files_and_tricks_are_rejected(self):
        for path in ("live_record/otro.mp4", "../cms/settings.py", "userlogos/../live_record/x.mp4", "", "hls/"):
            self.assertEqual(self.status(self.user, path), 403, path)
        self.assertEqual(self.client_for(self.admin).get("/_media_auth", HTTP_MEDIA_AUTH_PATH="/media/x").status_code, 403)

    def test_logos_and_thumbnails(self):
        self.assertEqual(self.status(None, "userlogos/user.jpg"), 204)
        self.assertEqual(self.status(None, "original/thumbnails/user/a/x.jpg"), 403)
        self.assertEqual(self.status(self.user, "original/thumbnails/user/a/x.jpg"), 204)


class UserDeletionTests(AccessTestCase):
    def test_manager_cannot_delete_admin_manager_or_self(self):
        other = create_account(username="manager2", email="m2@example.com", is_manager=True)
        client = self.client_for(self.manager)
        for name in ("jefe", other.username, "manager", "comun,jefe"):
            self.assertEqual(client.delete(f"/api/v1/manage_users?tokens={name}").status_code, 403, name)
        self.assertEqual(client.delete("/api/v1/users/jefe").status_code, 403)
        self.assertEqual(User.objects.count(), 5)
        self.assertTrue(Media.objects.filter(pk=self.media.pk).exists())

    def test_allowed_deletions(self):
        self.assertEqual(self.client_for(self.manager).delete("/api/v1/manage_users?tokens=comun").status_code, 204)
        admin = self.client_for(self.admin)
        self.assertEqual(admin.delete("/api/v1/manage_users?tokens=manager").status_code, 204)
        self.assertEqual(admin.delete("/api/v1/manage_users?tokens=jefe").status_code, 403)
        self.assertEqual(set(User.objects.values_list("username", flat=True)), {"jefe", "editor"})


class AdsPermissionTests(AccessTestCase):
    def test_only_editors_manage_ads(self):
        ad = Ads.objects.create(name="a", url="https://example.com/v.xml")
        user = self.client_for(self.user)
        body = json.dumps({"ad_id": ad.id, "category_ids": [1]})
        user.post("/ads", {"name": "b", "url": "https://example.com/b.xml"})
        self.assertEqual(user.get("/api/v1/ads").status_code, 403)
        self.assertEqual(user.delete(f"/api/v1/ads?tokens={ad.id}").status_code, 403)
        for url in ("/api/assign-ad-to-all-media/", "/api/assign-ad-to-media-by-category/"):
            self.assertEqual(user.post(url, body, content_type="application/json").status_code, 403)
        self.assertEqual(Ads.objects.count(), 1)

        editor = self.client_for(self.editor)
        editor.post("/ads", {"name": "b", "url": "https://example.com/b.xml"})
        self.assertEqual(Ads.objects.count(), 2)
        self.assertEqual(editor.post("/api/assign-ad-to-all-media/", body, content_type="application/json").status_code, 200)


class AccountsTests(AccessTestCase):
    def test_signup_is_closed(self):
        client = Client()
        client.post("/accounts/signup/", {"username": "intruso", "name": "x", "email": "i@example.com", "password1": "ClaveQA-2026x", "password2": "ClaveQA-2026x"})
        self.assertFalse(User.objects.filter(username="intruso").exists())
        self.assertNotContains(client.get("/accounts/login/"), "regístrate")

    def test_admin_creates_a_user_that_can_log_in(self):
        client = self.client_for(self.admin)
        data = {"username": "nueva", "name": "Nueva", "email": "nueva@example.com", "password1": "ClaveQA-2026x", "password2": "ClaveQA-2026x", "is_editor": "on"}
        self.assertEqual(client.get("/admin/users/user/add/").status_code, 200)
        self.assertEqual(client.post("/admin/users/user/add/", data).status_code, 302)
        created = User.objects.get(username="nueva")
        self.assertTrue(created.is_editor)
        self.assertTrue(Client().login(username="nueva", password="ClaveQA-2026x"))
        self.assertEqual(client.get(f"/admin/users/user/{created.pk}/change/").status_code, 200)
        self.assertEqual(client.get(f"/admin/users/user/{created.pk}/password/").status_code, 200)

    def test_user_media_page_redirects_to_the_profile(self):
        create_account(username="ana-maria", email="ana@example.com")
        client = self.client_for(self.user)
        self.assertRedirects(client.get("/user/ana-maria/media"), "/user/ana-maria/")
        self.assertRedirects(client.get("/user/noexiste/media"), "/members")
        for page in ("live", "recorded", "playlists", "about"):
            self.assertEqual(client.get(f"/user/ana-maria/{page}").status_code, 200, page)

    def test_contact_page_is_gone(self):
        self.assertEqual(self.client_for(self.admin).get("/contact").status_code, 404)


class SubtitleTests(AccessTestCase):
    def test_languages_are_available_and_subtitle_uploads(self):
        spanish = Language.objects.get(code="es")
        srt = SimpleUploadedFile("s.srt", "1\n00:00:01,000 --> 00:00:03,000\n¡Hola!\n".encode())
        self.client_for(self.admin).post(f"/add_subtitle?m={self.media.friendly_token}", {"language": spanish.id, "subtitle_file": srt})
        self.assertEqual(self.media.subtitles.count(), 1)

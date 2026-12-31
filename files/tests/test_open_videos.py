from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, override_settings

from files.models import Media, Subtitle, Language
from files.tests.test_access_control import GIF, AccessTestCase


class OpenVideoTests(AccessTestCase):
    """El portal exige sesión, salvo para ver videos públicos y no listados"""

    def setUp(self):
        super().setUp()
        self.token = self.media.friendly_token
        self.set(media_type="video", title="Titulo reservado")

    def set(self, **values):
        Media.objects.filter(pk=self.media.pk).update(**values)

    def urls(self):
        return (f"/view?m={self.token}", f"/embed?m={self.token}", f"/api/v1/media/{self.token}")

    def statuses(self, user=None):
        client = self.client_for(user)
        return [client.get(url).status_code for url in self.urls()]

    def test_public_and_unlisted_videos_open_without_login(self):
        for state in ("public", "unlisted"):
            self.set(state=state)
            self.assertEqual(self.statuses(), [200, 200, 200], state)
            self.assertContains(Client().get(self.urls()[1]), "m3u8")

    def test_private_videos_live_signals_and_other_types_stay_closed(self):
        for values in ({"state": "private"}, {"state": "public", "stream": "https://x/live"}, {"state": "public", "stream": "", "media_type": "image"}):
            self.set(**values)
            self.assertEqual(self.statuses(), [302, 302, 302], values)

    def test_the_rest_of_the_portal_stays_closed(self):
        self.set(state="public")
        client = Client()
        for url in ("/", "/latest", "/members", "/api/v1/media", "/api/v1/search?q=x", f"/api/v1/media/{self.token}/comments", f"/edit?m={self.token}"):
            self.assertEqual(client.get(url).status_code, 302, url)
        for method in (client.post, client.put, client.delete):
            self.assertEqual(method(self.urls()[2]).status_code, 302)
        self.assertTrue(Media.objects.filter(pk=self.media.pk).exists())

    def test_visitors_do_not_see_related_media(self):
        Media.objects.create(user=self.manager, title="otro", media_file=SimpleUploadedFile("b.gif", GIF, content_type="image/gif"))
        Media.objects.update(state="public", listable=True)
        self.assertEqual(Client().get(self.urls()[2]).json()["related_media"], [])
        self.assertTrue(self.client_for(self.admin).get(self.urls()[2]).json()["related_media"])

    def test_private_playback_address_only_for_owner_and_editors(self):
        with patch("files.views._user_has_media_access", return_value=True):
            for url in self.urls()[:2]:
                response = self.client_for(self.user).get(url)
                self.assertNotContains(response, "m3u8")
                self.assertNotContains(response, "Titulo reservado")
                for user in (self.manager, self.editor, self.admin):
                    self.assertContains(self.client_for(user).get(url), "m3u8")
            self.assertEqual(self.client_for(self.user).get(self.urls()[2]).status_code, 401)

    def test_user_without_subscription_sees_open_videos_only(self):
        self.assertEqual(self.statuses(self.user)[0], 403)
        self.assertEqual(self.statuses(self.user)[2], 403)
        self.set(state="public")
        self.assertEqual(self.statuses(self.user), [200, 200, 200])

    @override_settings(GLOBAL_LOGIN_REQUIRED=True)
    def test_images_and_subtitles_of_open_videos(self):
        image, srt = "original/thumbnails/user/a/x.jpg", "original/subtitles/user/a/s.srt"
        self.set(poster=image)
        Subtitle.objects.bulk_create([Subtitle(media=self.media, user=self.manager, language=Language.objects.first(), subtitle_file=srt)])

        def status(path):
            return Client().get("/_media_auth", MEDIA_AUTH_PATH=f"/media/{path}").status_code

        self.assertEqual([status(image), status(srt)], [403, 403])
        self.set(state="public")
        self.assertEqual([status(image), status(srt)], [204, 204])
        self.assertEqual(status("original/thumbnails/user/a/otro.jpg"), 403)
        self.assertEqual(status(self.media.media_file.name), 403)

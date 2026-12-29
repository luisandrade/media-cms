import base64
import hashlib
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.test import RequestFactory, SimpleTestCase, override_settings

from files.cdn_balancer import get_balanced_hosts_for_request
from files.views import _build_wowza_vod_playback_entry

TEMPLATE = "savalvms-vod/smil:{media_id}.smil/playlist.m3u8"


@override_settings(
    WOWZA_VOD_SMIL_PATH_TEMPLATE=TEMPLATE,
    WOWZA_VOD_SECRET="test-secret",
    WOWZA_VOD_SECURE_TOKEN_ENABLED=True,
    WOWZA_TOKEN_NAME="wowzatoken",
    WOWZA_SECURE_TOKEN_HASH_ALGORITHM="SHA-256",
    WOWZA_SECURE_TOKEN_TTL_SECONDS=86400,
)
class WowzaVodTokenTests(SimpleTestCase):
    @patch("files.views.time.time", return_value=1000)
    def test_signs_app_and_stream_with_expiry(self, _time):
        entry = _build_wowza_vod_playback_entry("abc123", "vod.example.com")

        parts = urlsplit(entry["url"])
        query = parse_qs(parts.query)
        signed = "savalvms-vod/smil:abc123.smil?test-secret&wowzatokenendtime=87400&wowzatokenstarttime=0"
        expected = base64.urlsafe_b64encode(hashlib.sha256(signed.encode()).digest()).decode()

        self.assertEqual(parts.netloc, "vod.example.com")
        self.assertEqual(parts.path, "/savalvms-vod/smil:abc123.smil/playlist.m3u8")
        self.assertEqual(query["wowzatokenendtime"], ["87400"])
        self.assertEqual(query["wowzatokenhash"], [expected])
        self.assertNotIn("test-secret", entry["url"])

    @override_settings(WOWZA_VOD_SECURE_TOKEN_ENABLED=False)
    def test_unsigned_when_disabled(self):
        entry = _build_wowza_vod_playback_entry("abc123", "vod.example.com")
        self.assertEqual(entry, {"url": "https://vod.example.com/savalvms-vod/smil:abc123.smil/playlist.m3u8", "token": None})

    @override_settings(WOWZA_VOD_SECRET="")
    def test_unsigned_and_logged_when_secret_missing(self):
        with self.assertLogs("files.views", level="ERROR"):
            entry = _build_wowza_vod_playback_entry("abc123", "vod.example.com")
        self.assertIsNone(entry["token"])


@override_settings(CDN_BALANCER_ENABLED=False, WOWZA_HOST_DEFAULT="live.example.com")
class WowzaVodHostTests(SimpleTestCase):
    def _hosts(self):
        return get_balanced_hosts_for_request(RequestFactory().get("/"))

    @override_settings(WOWZA_VOD_HOST="vod.example.com")
    def test_vod_host_does_not_change_live_host(self):
        self.assertEqual((self._hosts().vod_host, self._hosts().live_host), ("vod.example.com", "live.example.com"))

    @override_settings(WOWZA_VOD_HOST="")
    def test_vod_host_falls_back_to_default(self):
        self.assertEqual(self._hosts().vod_host, "live.example.com")

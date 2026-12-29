import os
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from unittest.mock import patch

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from files.models import EncodeProfile, Encoding, Media, generate_smil, smil_file_path
from files.tests.user_utils import create_account


class SmilGenerationTests(TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        media_root = os.path.join(root.name, "media_files") + "/"
        os.makedirs(media_root)
        settings_override = override_settings(MEDIA_ROOT=media_root)
        settings_override.enable()
        self.addCleanup(settings_override.disable)
        for target in ("files.tasks.create_hls", "files.models.Media.media_init"):
            patcher = patch(target, return_value=True)
            patcher.start()
            self.addCleanup(patcher.stop)

        self.media = Media.objects.create(
            user=create_account(username="smiluser", password="pass1234", email="smil@example.com"),
            title="Video",
            media_file=SimpleUploadedFile("video.mp4", b"fake", content_type="video/mp4"),
            media_type="video",
        )
        Media.objects.filter(pk=self.media.pk).update(duration=10, encoding_status="running")
        self.encodings = {
            res: Encoding.objects.create(
                media=self.media,
                profile=EncodeProfile.objects.create(name=f"smil-{res}", extension="mp4", resolution=res, codec="h264"),
                status="running",
            )
            for res in (240, 1080)
        }

    def finish(self, resolution, size, name="video.mp4"):
        encoding = Encoding.objects.get(pk=self.encodings[resolution].pk)
        encoding.status = "success"
        encoding.media_file.save(name, ContentFile(b"x" * size))

    def fail(self, resolution):
        encoding = Encoding.objects.get(pk=self.encodings[resolution].pk)
        encoding.status = "fail"
        encoding.save(update_fields=["status"])

    def status(self):
        return Media.objects.get(pk=self.media.pk).encoding_status

    def videos(self):
        return ET.parse(smil_file_path(self.media)).findall("./body/switch/video")

    def test_first_quality_creates_smil_and_next_one_updates_it(self):
        self.finish(1080, 5000)
        self.assertEqual(len(self.videos()), 1)
        self.assertEqual(self.status(), "success")

        self.finish(240, 1000)
        self.assertEqual([v.get("system-bitrate") for v in self.videos()], ["800", "4000"])

    def test_smil_survives_when_last_quality_fails(self):
        self.finish(240, 1000)
        self.fail(1080)
        self.assertEqual(len(self.videos()), 1)
        self.assertEqual(self.status(), "success")

    def test_not_ready_when_smil_cannot_be_written(self):
        with patch("files.models.os.replace", side_effect=OSError("disk")), self.assertLogs("files.models", level="ERROR"):
            self.finish(240, 1000)
        self.assertEqual(self.status(), "waiting_smil")
        self.assertEqual([f for f in os.listdir(os.path.dirname(smil_file_path(self.media))) if ".smil" in f], [])

    def test_bitrate_falls_back_to_resolution_without_duration(self):
        Media.objects.filter(pk=self.media.pk).update(duration=0)
        self.finish(240, 1000)
        self.assertEqual(self.videos()[0].get("system-bitrate"), "240000")

    def test_file_name_is_escaped(self):
        self.finish(240, 1000)
        Encoding.objects.filter(pk=self.encodings[240].pk).update(media_file="encoded/1/a&b.mp4")
        with patch("files.models.os.path.getsize", return_value=1000):
            generate_smil(self.media)
        self.assertEqual(self.videos()[0].get("src"), "/encoded/1/a&b.mp4")

    def test_includes_real_dimensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "v.mp4")
            cmd = [settings.FFMPEG_COMMAND, "-v", "error", "-f", "lavfi", "-i", "testsrc=size=426x240:rate=10", "-t", "1", "-pix_fmt", "yuv420p", path]
            subprocess.run(cmd, check=True)
            with open(path, "rb") as f:
                content = f.read()
        encoding = Encoding.objects.get(pk=self.encodings[240].pk)
        encoding.status = "success"
        encoding.media_file.save("video.mp4", ContentFile(content))
        video = self.videos()[0]
        self.assertEqual((video.get("width"), video.get("height")), ("426", "240"))

    def test_dimensions_are_omitted_when_unreadable(self):
        self.finish(240, 1000)
        self.assertNotIn("width", self.videos()[0].attrib)

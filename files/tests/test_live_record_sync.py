import os
import tempfile
from unittest.mock import Mock, patch

from django.conf import settings
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from files.methods import _requeue_live_record_media, sync_live_record_media


class LiveRecordSyncTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.user = Mock()
        self.user.channels.order_by.return_value.first.return_value = Mock()

    def _create_file(self, folder, name, content=b"video-data"):
        path = os.path.join(folder, name)
        with open(path, "wb") as handle:
            handle.write(content)
        return path

    @override_settings(LIVE_RECORD_SYNC_MIN_AGE_SECONDS=0)
    def test_sync_live_record_media_skips_temporary_files(self):
        with tempfile.TemporaryDirectory() as media_root:
            folder = os.path.join(media_root, "live_record")
            os.makedirs(folder)
            self._create_file(folder, "live.mp4.temp")

            with override_settings(MEDIA_ROOT=media_root):
                with patch("files.methods.models.Media") as media_model:
                    result = sync_live_record_media(self.user, folder=folder)

        self.assertEqual(result["created"], [])
        self.assertEqual(len(result["skipped"]), 1)
        self.assertEqual(result["skipped"][0]["reason"], "temporary")
        media_model.assert_not_called()

    @override_settings(LIVE_RECORD_SYNC_MIN_AGE_SECONDS=0)
    def test_sync_live_record_media_waits_until_file_is_stable(self):
        with tempfile.TemporaryDirectory() as media_root:
            folder = os.path.join(media_root, "live_record")
            os.makedirs(folder)
            self._create_file(folder, "live.mp4")

            with override_settings(MEDIA_ROOT=media_root):
                with patch("files.methods.get_file_type", return_value="video"):
                    with patch("files.methods._update_live_record_media"):
                        with patch("files.methods.models.Media") as media_model:
                            media_model.objects.filter.return_value.first.return_value = None
                            media_instance = Mock()
                            media_model.return_value = media_instance

                            first_result = sync_live_record_media(self.user, folder=folder)
                            second_result = sync_live_record_media(self.user, folder=folder)

        self.assertEqual(first_result["created"], [])
        self.assertEqual(first_result["skipped"][0]["reason"], "changing")
        self.assertEqual(len(second_result["created"]), 1)
        media_instance.save.assert_called_once()

    def test_requeue_live_record_media_skips_when_encoding_is_in_progress(self):
        media = Mock()
        media.media_type = "video"

        encodings = Mock()
        media.encodings.exclude.return_value = encodings

        final_encodings = Mock()
        encodings.filter.return_value = final_encodings
        final_encodings.exists.side_effect = [False, True]

        result = _requeue_live_record_media(media)

        self.assertFalse(result)
        media.set_media_type.assert_not_called()
        media.save.assert_not_called()
        media.encode.assert_not_called()

    @override_settings(LIVE_RECORD_SYNC_MIN_AGE_SECONDS=0)
    def test_sync_live_record_media_keeps_visibility_of_existing_media(self):
        with tempfile.TemporaryDirectory() as media_root:
            folder = os.path.join(media_root, "live_record")
            os.makedirs(folder)
            self._create_file(folder, "live.mp4")

            for state in ("private", "public"):
                with self.subTest(state=state), override_settings(MEDIA_ROOT=media_root):
                    media = Mock(state=state, is_reviewed=False)
                    with patch("files.methods.get_file_type", return_value="video"):
                        with patch("files.methods._requeue_live_record_media") as requeue:
                            with patch("files.methods.models.Media") as media_model:
                                media_model.objects.filter.return_value.first.return_value = media
                                sync_live_record_media(self.user, folder=folder, publish=True)
                                result = sync_live_record_media(self.user, folder=folder, publish=True)

                    self.assertEqual(result["updated"], [media])
                    requeue.assert_called_with(media)
                    self.assertEqual(media.state, state)
                    self.assertFalse(media.is_reviewed)
                    media.save.assert_not_called()

    def test_live_recordings_are_not_published_by_default(self):
        self.assertFalse(settings.LIVE_RECORD_SYNC_PUBLISH)

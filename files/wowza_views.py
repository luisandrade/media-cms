from django.conf import settings
from django.core.paginator import EmptyPage, Paginator
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
import requests
import time
from rest_framework import permissions
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import WowzaApplication
from .permissions import IsMediacmsAdmin
from .wowza import (
    WowzaAPIError,
    WowzaClient,
    generate_wowza_publish_password,
    generate_wowza_token,
    validate_wowza_app_name,
    wowza_has_incoming_streams,
    wowza_streaming_file_directory,
)


class WowzaStatusView(APIView):
    permission_classes = (IsMediacmsAdmin,)
    parser_classes = (JSONParser,)

    def get(self, request, format=None):
        try:
            payload = WowzaClient().status()
        except WowzaAPIError as exc:
            return Response(
                {
                    "success": False,
                    "message": str(exc),
                    "data": exc.data,
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response({"success": True, "data": payload})


class WowzaApplicationCreateView(APIView):
    permission_classes = (IsMediacmsAdmin,)
    parser_classes = (JSONParser,)

    def get(self, request, format=None):
        page = parse_positive_int(request.GET.get("page"), default=1)
        page_size = min(parse_positive_int(request.GET.get("page_size"), default=10), 50)
        applications = WowzaApplication.objects.select_related("created_by").order_by("-add_date", "name")
        paginator = Paginator(applications, page_size)

        try:
            page_obj = paginator.page(page)
        except EmptyPage:
            page_obj = paginator.page(paginator.num_pages or 1)

        live_statuses = live_statuses_for_applications(page_obj.object_list)
        recording_statuses = recording_statuses_for_applications(page_obj.object_list)

        return Response(
            {
                "success": True,
                "count": paginator.count,
                "max_applications": get_wowza_max_applications(),
                "available_applications": available_wowza_applications_count(paginator.count),
                "page": page_obj.number,
                "page_size": page_size,
                "total_pages": paginator.num_pages,
                "results": [
                    serialize_wowza_application(
                        app,
                        is_live=live_statuses.get(app.name, False),
                        recording_status=recording_statuses.get(app.name),
                    )
                    for app in page_obj.object_list
                ],
            }
        )

    def post(self, request, format=None):
        try:
            name = validate_wowza_app_name(request.data.get("name"))
        except ValueError as exc:
            return Response({"success": False, "message": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        try:
            schedule_id = validate_wowza_app_name(request.data.get("schedule_id") or name)
        except ValueError as exc:
            return Response({"success": False, "message": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        if not can_create_wowza_application(name):
            max_applications = get_wowza_max_applications()
            return Response(
                {
                    "success": False,
                    "message": f"No se pueden crear más de {max_applications} aplicaciones Wowza.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        publish_username = name
        publish_password = generate_wowza_publish_password()

        try:
            payload = WowzaClient().create_live_application(
                name=name,
                storage_user_id=request.user.id,
                schedule_id=schedule_id,
                publish_username=publish_username,
                publish_password=publish_password,
            )
        except WowzaAPIError as exc:
            return Response(
                {
                    "success": False,
                    "message": str(exc),
                    "data": exc.data,
                },
                status=status.HTTP_409_CONFLICT if exc.status_code == 409 else status.HTTP_502_BAD_GATEWAY,
            )

        app, created = WowzaApplication.objects.update_or_create(
            name=name,
            defaults={
                "schedule_id": schedule_id,
                "app_type": "Live",
                "storage_dir": wowza_streaming_file_directory(),
                "publish_username": publish_username,
                "publish_password": publish_password,
                "is_active": True,
                "created_by": request.user,
                "response_payload": payload,
            },
        )

        return Response(
            {
                **payload,
                "created_in_mediacms": created,
                "wowza_application": serialize_wowza_application(app),
            },
            status=status.HTTP_201_CREATED,
        )


class WowzaApplicationDetailView(APIView):
    permission_classes = (IsMediacmsAdmin,)
    parser_classes = (JSONParser, FormParser, MultiPartParser)

    def patch(self, request, app_id, format=None):
        app = get_object_or_404(WowzaApplication, id=app_id)
        stream_title = str(request.data.get("stream_title") or "").strip()
        countdown_raw = str(request.data.get("countdown_at") or "").strip()
        poster_image = request.FILES.get("poster_image")
        remove_poster = str(request.data.get("remove_poster") or "").lower() in {"1", "true", "yes"}

        if len(stream_title) > 160:
            return Response(
                {"success": False, "message": "El título no puede superar 160 caracteres."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        countdown_at = None
        if countdown_raw:
            countdown_at = parse_datetime(countdown_raw)
            if countdown_at is None:
                return Response(
                    {"success": False, "message": "La fecha de cuenta regresiva no es válida."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if timezone.is_naive(countdown_at):
                countdown_at = timezone.make_aware(countdown_at, timezone.get_current_timezone())

        old_poster = app.poster_image.name if app.poster_image else ""
        old_poster_storage = app.poster_image.storage if app.poster_image else None
        app.stream_title = stream_title
        app.countdown_at = countdown_at
        if remove_poster and app.poster_image:
            app.poster_image.delete(save=False)
            app.poster_image = None
        if poster_image:
            if old_poster and old_poster_storage and old_poster_storage.exists(old_poster):
                old_poster_storage.delete(old_poster)
            app.poster_image = poster_image
        app.save(update_fields=["stream_title", "poster_image", "countdown_at", "update_date"])

        return Response(
            {
                "success": True,
                "message": "Datos del stream actualizados correctamente.",
                "wowza_application": serialize_wowza_application(app),
            }
        )

    def delete(self, request, app_id, format=None):
        app = get_object_or_404(WowzaApplication, id=app_id)
        client = WowzaClient()

        try:
            if app.publish_username:
                try:
                    client.delete_publisher(app_name=app.name, publisher_name=app.publish_username)
                except WowzaAPIError as exc:
                    if exc.status_code != 404:
                        raise
            payload = client.delete_live_application(name=app.name)
        except WowzaAPIError as exc:
            return Response(
                {
                    "success": False,
                    "message": str(exc),
                    "data": exc.data,
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        app_name = app.name
        app.delete()
        return Response(
            {
                "success": True,
                "message": f"Aplicación {app_name} eliminada correctamente.",
                "data": payload,
            }
        )


class WowzaApplicationRecordingView(APIView):
    permission_classes = (IsMediacmsAdmin,)
    parser_classes = (JSONParser, FormParser, MultiPartParser)

    def post(self, request, app_id, format=None):
        app = get_object_or_404(WowzaApplication, id=app_id)
        action = (request.data.get("action") or "start").strip().lower()

        if action == "stop":
            return self.stop_recording(app)

        if action != "start":
            return Response(
                {
                    "success": False,
                    "message": "Acción de recording no válida.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            payload = WowzaClient().start_stream_recording(app_name=app.name)
            app.recording_enabled = True
            app.save(update_fields=["recording_enabled", "update_date"])
        except WowzaAPIError as exc:
            return Response(
                {
                    "success": False,
                    "message": str(exc),
                    "data": exc.data,
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {
                "success": True,
                "message": f"Recording iniciado para {app.name}.",
                "data": payload,
                "is_recording": True,
                "wowza_application": serialize_wowza_application(app),
            }
        )

    def delete(self, request, app_id, format=None):
        app = get_object_or_404(WowzaApplication, id=app_id)
        return self.stop_recording(app)

    def stop_recording(self, app):
        # Antes de detenerla, para que restore_wowza_recorders_task no la reactive.
        was_enabled = app.recording_enabled
        app.recording_enabled = False
        app.save(update_fields=["recording_enabled", "update_date"])
        try:
            payload = WowzaClient().stop_stream_recording(app_name=app.name)
        except WowzaAPIError as exc:
            if exc.status_code != 404:
                app.recording_enabled = was_enabled
                app.save(update_fields=["recording_enabled", "update_date"])
                return Response(
                    {
                        "success": False,
                        "message": str(exc),
                        "data": exc.data,
                    },
                    status=status.HTTP_502_BAD_GATEWAY,
                )
            payload = {"success": True, "message": "No había un recording activo en Wowza."}

        return Response(
            {
                "success": True,
                "message": f"Recording detenido para {app.name}.",
                "data": payload,
                "is_recording": False,
                "wowza_application": serialize_wowza_application(app),
            }
        )


class WowzaLiveApplicationListView(APIView):
    permission_classes = (permissions.IsAuthenticated,)
    parser_classes = (JSONParser,)

    def get(self, request, format=None):
        page = parse_positive_int(request.GET.get("page"), default=1)
        page_size = min(parse_positive_int(request.GET.get("page_size"), default=12), 50)
        applications = list(WowzaApplication.objects.filter(is_active=True).select_related("created_by").order_by("-add_date", "name"))
        live_statuses = live_statuses_for_applications(applications)
        paginator = Paginator(applications, page_size)

        try:
            page_obj = paginator.page(page)
        except EmptyPage:
            page_obj = paginator.page(paginator.num_pages or 1)

        return Response(
            {
                "count": paginator.count,
                "next": next_page_url(request, page_obj) if page_obj.has_next() else None,
                "previous": previous_page_url(request, page_obj) if page_obj.has_previous() else None,
                "results": [
                    serialize_public_wowza_live_application(app, request=request, is_live=live_statuses.get(app.name, False))
                    for app in page_obj.object_list
                ],
            }
        )


def live_statuses_for_applications(applications):
    client = WowzaClient()
    statuses = {}

    for app in applications:
        try:
            statuses[app.name] = wowza_has_incoming_streams(client.incoming_streams(app_name=app.name))
        except WowzaAPIError:
            statuses[app.name] = False

        if not statuses[app.name]:
            statuses[app.name] = hls_playlist_is_live(hls_url_for_application(app.name))

        if not statuses[app.name]:
            statuses[app.name] = hls_playlist_is_live(hls_url_for_application(app.name, secure_token=False))

    return statuses


def recording_statuses_for_applications(applications):
    client = WowzaClient()
    statuses = {}

    for app in applications:
        try:
            payload = client.get_stream_recorder(app_name=app.name)
            statuses[app.name] = serialize_recording_status(payload)
        except WowzaAPIError:
            statuses[app.name] = serialize_recording_status(None)

    return statuses


def serialize_recording_status(payload):
    state = find_key_in_payload(payload, "recorderState") or ""
    current_file = find_key_in_payload(payload, "currentFile") or ""
    base_file = find_key_in_payload(payload, "baseFile") or ""
    normalized_state = normalize_recording_state(state)
    is_recording = recording_state_is_active(state)
    is_waiting = "waiting" in normalized_state and "stream" in normalized_state
    return {
        "is_recording": is_recording,
        "is_recording_waiting": is_waiting,
        "is_recording_active": is_recording or is_waiting,
        "recording_state": state,
        "recording_file": current_file or base_file,
    }


def recording_state_is_active(state):
    normalized = normalize_recording_state(state)
    if not normalized:
        return False
    stopped_words = ("stop", "stopped", "waiting", "error", "idle", "not recording")
    if any(word in normalized for word in stopped_words):
        return False
    return "record" in normalized or "running" in normalized or "started" in normalized


def normalize_recording_state(state):
    return str(state or "").strip().lower().replace("_", " ").replace("-", " ")


def find_key_in_payload(payload, key):
    if isinstance(payload, dict):
        if key in payload:
            return payload.get(key)
        for value in payload.values():
            found = find_key_in_payload(value, key)
            if found not in (None, ""):
                return found
    elif isinstance(payload, list):
        for value in payload:
            found = find_key_in_payload(value, key)
            if found not in (None, ""):
                return found
    return None


def hls_url_for_application(app_name, *, secure_token=None):
    stream_name = settings.WOWZA_PUSH_PUBLISH_STREAM_NAME
    wowza_host = settings.WOWZA_HOST_DEFAULT
    url = f"https://{wowza_host}/{app_name}/{stream_name}/playlist.m3u8"
    if secure_token is None:
        secure_token = bool(getattr(settings, "WOWZA_SECURE_TOKEN_ENABLED", True))
    if not secure_token:
        return url

    ttl_seconds = int(getattr(settings, "WOWZA_SECURE_TOKEN_TTL_SECONDS", 86400) or 0)
    endtime = int(time.time()) + ttl_seconds if ttl_seconds > 0 else 0
    token = generate_wowza_token(
        f"{app_name}/{stream_name}",
        getattr(settings, "WOWZA_LIVE_SECRET", ""),
        token_name=getattr(settings, "WOWZA_TOKEN_NAME", "wowzatoken"),
        hash_algorithm=getattr(settings, "WOWZA_SECURE_TOKEN_HASH_ALGORITHM", "SHA-256"),
        start=0,
        end=endtime,
    )
    return f"{url}?{token}"


def hls_playlist_is_live(url):
    try:
        response = requests.get(
            url,
            headers={"Cache-Control": "no-cache", "Pragma": "no-cache"},
            timeout=getattr(settings, "WOWZA_LIVE_STATUS_TIMEOUT_SECONDS", 3),
        )
    except requests.RequestException:
        return False

    if response.status_code >= 400:
        return False

    content_type = response.headers.get("Content-Type", "")
    body = response.text or ""
    return "#EXTM3U" in body or "mpegurl" in content_type.lower()


def can_create_wowza_application(name):
    max_applications = get_wowza_max_applications()
    if max_applications <= 0:
        return True
    if WowzaApplication.objects.filter(name=name).exists():
        return True
    return WowzaApplication.objects.count() < max_applications


def available_wowza_applications_count(current_count):
    max_applications = get_wowza_max_applications()
    if max_applications <= 0:
        return None
    return max(max_applications - current_count, 0)


def get_wowza_max_applications():
    try:
        return int(getattr(settings, "WOWZA_MAX_APPLICATIONS", 10))
    except (TypeError, ValueError):
        return 10


def next_page_url(request, page_obj):
    return paginated_url(request, page_obj.next_page_number())


def previous_page_url(request, page_obj):
    return paginated_url(request, page_obj.previous_page_number())


def paginated_url(request, page):
    query_params = request.GET.copy()
    query_params["page"] = page
    return request.build_absolute_uri(f"{request.path}?{query_params.urlencode()}")


def serialize_public_wowza_live_application(app, *, request, is_live=False):
    poster_url = app.poster_image.url if app.poster_image else ""
    return {
        "id": f"wowza-{app.id}",
        "title": app.stream_title or app.name,
        "description": "Señal en vivo",
        "url": request.build_absolute_uri(reverse("wowza_live_view", args=[app.name])),
        "media_type": "video",
        "duration": None,
        "views": 0,
        "thumbnail_url": request.build_absolute_uri(poster_url) if poster_url else "",
        "preview_url": request.build_absolute_uri(poster_url) if poster_url else "",
        "stream": "",
        "is_live": is_live,
        "author_name": app.created_by.username if app.created_by else "",
        "author_profile": request.build_absolute_uri("/") if app.created_by else "",
        "add_date": app.add_date.isoformat() if app.add_date else "",
        "countdown_at": app.countdown_at.isoformat() if app.countdown_at else "",
    }


def serialize_wowza_application(app, *, is_live=False, recording_status=None):
    stream_name = settings.WOWZA_PUSH_PUBLISH_STREAM_NAME
    wowza_host = settings.WOWZA_HOST_DEFAULT
    recording_status = recording_status or serialize_recording_status(None)

    return {
        "id": app.id,
        "name": app.name,
        "schedule_id": app.schedule_id,
        "stream_title": app.stream_title,
        "poster_image_url": app.poster_image.url if app.poster_image else "",
        "countdown_at": app.countdown_at.isoformat() if app.countdown_at else "",
        "app_type": app.app_type,
        "storage_dir": app.storage_dir,
        "publish_username": app.publish_username,
        "publish_password": app.publish_password,
        "rtmp_url": f"rtmp://{wowza_host}/{app.name}",
        "stream_name": stream_name,
        "hls_url": hls_url_for_application(app.name),
        "is_live": is_live,
        "is_recording": recording_status["is_recording"],
        "is_recording_waiting": recording_status["is_recording_waiting"],
        "is_recording_active": recording_status["is_recording_active"],
        "recording_state": recording_status["recording_state"],
        "recording_file": recording_status["recording_file"],
        "is_active": app.is_active,
        "created_by": app.created_by.username if app.created_by else "",
        "add_date": app.add_date.isoformat() if app.add_date else "",
        "update_date": app.update_date.isoformat() if app.update_date else "",
    }


def parse_positive_int(value, *, default):
    try:
        parsed = int(value or default)
    except (TypeError, ValueError):
        return default
    return max(parsed, 1)

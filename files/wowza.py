import base64
import hashlib
import logging
import re
import secrets
import string
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import quote

import requests
from django.conf import settings
from requests.auth import HTTPDigestAuth


WOWZA_APP_NAME_INVALID_CHARS_RE = re.compile(r"[<>:'\"/\\|?*~]")
WOWZA_APP_NAME_INVALID_MESSAGE = 'El nombre no puede contener <, >, :, comillas, /, \\, |, ?, *, .. o ~.'


logger = logging.getLogger(__name__)


class WowzaAPIError(Exception):
    def __init__(self, message, *, status_code=None, data=None):
        super().__init__(message)
        self.status_code = status_code
        self.data = data


WOWZA_TOKEN_HASHERS = {
    "SHA-256": hashlib.sha256,
    "SHA256": hashlib.sha256,
    "SHA-384": hashlib.sha384,
    "SHA384": hashlib.sha384,
    "SHA-512": hashlib.sha512,
    "SHA512": hashlib.sha512,
}


def generate_wowza_token(
    stream,
    secret,
    *,
    token_name="wowzatoken",
    client_ip=None,
    start=0,
    end=0,
    hash_algorithm=None,
):
    hash_algorithm = hash_algorithm or getattr(settings, "WOWZA_SECURE_TOKEN_HASH_ALGORITHM", "SHA-256")
    hasher = WOWZA_TOKEN_HASHERS.get(str(hash_algorithm).upper(), hashlib.sha256)

    if client_ip:
        hash_parts = [client_ip, secret, f"{token_name}endtime={end}", f"{token_name}starttime={start}"]
    else:
        hash_parts = [secret, f"{token_name}endtime={end}", f"{token_name}starttime={start}"]

    to_hash = f"{stream}?{'&'.join(sorted(hash_parts))}"

    hash_bytes = hasher(to_hash.encode("utf-8")).digest()
    base64_hash = base64.urlsafe_b64encode(hash_bytes).decode("utf-8")

    params = [
        f"{token_name}starttime={start}",
        f"{token_name}endtime={end}",
        f"{token_name}hash={base64_hash}",
    ]

    if client_ip:
        params.append(client_ip)

    params.sort()
    return "&".join(params)


@dataclass
class WowzaClient:
    base_url: str = ""
    username: str = ""
    password: str = ""
    timeout: int = 5

    def __post_init__(self):
        self.base_url = (self.base_url or settings.WOWZA_ADMIN_API_BASE).rstrip("/")
        self.username = self.username or settings.WOWZA_ADMIN_USERNAME
        self.password = self.password or settings.WOWZA_ADMIN_PASSWORD
        self.timeout = self.timeout or settings.WOWZA_ADMIN_TIMEOUT_SECONDS

    def request(self, method, path, data=None):
        url = self.base_url + "/" + path.lstrip("/")
        try:
            response = requests.request(
                method,
                url,
                json=data,
                headers={
                    "Accept": "application/json; charset=utf-8",
                    "Content-Type": "application/json; charset=utf-8",
                },
                auth=HTTPDigestAuth(self.username, self.password),
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise WowzaAPIError("No fue posible conectar con Wowza.", data={"detail": str(exc)}) from exc

        try:
            payload = response.json()
        except ValueError:
            payload = {"body": response.text}

        if response.status_code >= 400:
            if isinstance(payload, dict):
                detail = payload.get("message") or payload.get("error") or payload.get("body") or response.reason
            else:
                detail = str(payload) or response.reason
            raise WowzaAPIError(detail, status_code=response.status_code, data=payload)

        return payload

    def status(self):
        return self.request("GET", "applications")

    def create_live_application(self, *, name, storage_user_id, schedule_id=None, publish_username=None, publish_password=None):
        """Crea una aplicación nueva. Nunca modifica una que ya exista en Wowza."""
        schedule_id = schedule_id or name
        app_data = wowza_live_application_payload(name=name, storage_user_id=storage_user_id)
        try:
            created = self.request("POST", "applications", app_data)
        except WowzaAPIError as exc:
            if exc.status_code != 409:
                raise
            raise WowzaAPIError(
                f"Ya existe una aplicación llamada {name} en Wowza. Usa otro nombre.",
                status_code=409,
                data=exc.data,
            ) from exc

        try:
            advanced = self.update_advanced_settings(name=name, schedule_id=schedule_id)
            publisher = self.create_publisher(
                app_name=name,
                publisher_name=publish_username or name,
                password=publish_password,
            )
            push_publish_map_entry = None
            if settings.WOWZA_PUSH_PUBLISH_HOST != settings.WOWZA_HOST_DEFAULT:
                # En el mismo servidor, la aplicación se reenviaría la señal a sí misma.
                push_publish_map_entry = self.create_push_publish_map_entry(app_name=name)
            # Siempre al final: crear el grabador arranca la aplicación, y Wowza
            # solo lee la clave de transmisión al arrancarla.
            stream_recorder = None
            if getattr(settings, "WOWZA_RECORD_SEGMENT_BY_DURATION_ENABLED", True):
                stream_recorder = self.create_stream_recorder(app_name=name)
        except WowzaAPIError:
            # El POST anterior tuvo éxito, así que la aplicación es nueva y
            # nuestra: se elimina para no dejarla a medias y permitir reintentar.
            try:
                self.delete_live_application(name=name)
            except WowzaAPIError:
                logger.exception("No se pudo eliminar la aplicación Wowza incompleta %s", name)
            raise
        return {
            "success": True,
            "application": created,
            "advanced_settings": advanced,
            "stream_recorder": stream_recorder,
            "push_publish_map_entry": push_publish_map_entry,
            "publisher": publisher,
        }

    def delete_live_application(self, *, name):
        deleted = self.request("DELETE", f"applications/{quote_wowza_path_segment(name)}")
        return {"success": True, "application": deleted}

    def create_publisher(self, *, app_name, publisher_name, password):
        payload = wowza_publisher_payload(publisher_name=publisher_name, password=password)
        try:
            return self.request("POST", f"applications/{quote_wowza_path_segment(app_name)}/publishers", payload)
        except WowzaAPIError as exc:
            if exc.status_code != 409:
                raise
            updated = self.update_publisher(app_name=app_name, publisher_name=publisher_name, password=password)
            return {"success": True, "message": "El publisher ya existía en Wowza y fue actualizado.", "data": updated}

    def update_publisher(self, *, app_name, publisher_name, password):
        return self.request(
            "PUT",
            f"applications/{quote_wowza_path_segment(app_name)}/publishers/{quote_wowza_path_segment(publisher_name)}",
            wowza_publisher_payload(publisher_name=publisher_name, password=password),
        )

    def delete_publisher(self, *, app_name, publisher_name):
        return self.request(
            "DELETE",
            f"applications/{quote_wowza_path_segment(app_name)}/publishers/{quote_wowza_path_segment(publisher_name)}",
        )

    def incoming_streams(self, *, app_name, instance_name="_definst_"):
        return self.request(
            "GET",
            (
                f"applications/{quote_wowza_path_segment(app_name)}/instances/"
                f"{quote_wowza_path_segment(instance_name)}/incomingstreams"
            ),
        )

    def create_push_publish_map_entry(self, *, app_name):
        entry_name = settings.WOWZA_PUSH_PUBLISH_ENTRY_NAME
        payload = wowza_push_publish_map_entry_payload(app_name=app_name)
        try:
            return self.request(
                "POST",
                f"applications/{quote_wowza_path_segment(app_name)}/pushpublish/mapentries",
                payload,
            )
        except WowzaAPIError as exc:
            if exc.status_code != 409:
                raise
            updated = self.update_push_publish_map_entry(app_name=app_name, entry_name=entry_name)
            return {
                "success": True,
                "message": "El map entry PushPublish ya existía en Wowza y fue actualizado.",
                "data": updated,
            }

    def update_push_publish_map_entry(self, *, app_name, entry_name):
        return self.request(
            "PUT",
            (
                f"applications/{quote_wowza_path_segment(app_name)}/pushpublish/mapentries/"
                f"{quote_wowza_path_segment(entry_name)}"
            ),
            wowza_push_publish_map_entry_payload(app_name=app_name),
        )

    def update_advanced_settings(self, *, name, schedule_id):
        return self.request("POST", f"applications/{quote_wowza_path_segment(name)}/adv", wowza_advanced_settings_payload(schedule_id))

    def stream_recorder_path(self, *, app_name, recorder_name=None, instance_name="_definst_"):
        recorder_name = recorder_name or getattr(settings, "WOWZA_RECORD_STREAM_NAME", settings.WOWZA_PUSH_PUBLISH_STREAM_NAME)
        return (
            f"applications/{quote_wowza_path_segment(app_name)}/instances/"
            f"{quote_wowza_path_segment(instance_name)}/streamrecorders/{quote_wowza_path_segment(recorder_name)}"
        )

    def stream_recorder_action_path(self, *, app_name, action, recorder_name=None, instance_name="_definst_"):
        return (
            f"{self.stream_recorder_path(app_name=app_name, recorder_name=recorder_name, instance_name=instance_name)}"
            f"/actions/{quote_wowza_path_segment(action)}"
        )

    def create_stream_recorder(self, *, app_name, recorder_name=None, instance_name="_definst_", replace_existing=False):
        recorder_name = recorder_name or getattr(settings, "WOWZA_RECORD_STREAM_NAME", settings.WOWZA_PUSH_PUBLISH_STREAM_NAME)
        path = self.stream_recorder_path(app_name=app_name, recorder_name=recorder_name, instance_name=instance_name)
        payload = wowza_stream_recorder_payload(
            app_name=app_name,
            recorder_name=recorder_name,
            instance_name=instance_name,
        )
        try:
            return self.request("POST", path, payload)
        except WowzaAPIError as exc:
            if exc.status_code != 409:
                raise
            if replace_existing:
                return self.request("PUT", path, wowza_stream_recorder_payload(app_name=app_name, recorder_name=recorder_name, instance_name=instance_name))
            return {
                "success": True,
                "message": "El stream recorder ya existía en Wowza.",
                "data": exc.data,
            }

    def start_stream_recording(self, *, app_name, recorder_name=None, instance_name="_definst_"):
        return self.create_stream_recorder(app_name=app_name, recorder_name=recorder_name, instance_name=instance_name, replace_existing=True)

    def get_stream_recorder(self, *, app_name, recorder_name=None, instance_name="_definst_"):
        return self.request(
            "GET",
            self.stream_recorder_path(app_name=app_name, recorder_name=recorder_name, instance_name=instance_name),
        )

    def restore_stream_recorder(self, *, app_name):
        """Vuelve a crear el grabador si falta: Wowza lo pierde al reiniciar la aplicación.

        Devuelve True solo si lo creó.
        """
        try:
            self.get_stream_recorder(app_name=app_name)
            return False
        except WowzaAPIError as exc:
            if exc.status_code != 404:
                raise

        try:
            application = self.request("GET", f"applications/{quote_wowza_path_segment(app_name)}")
        except WowzaAPIError as exc:
            if exc.status_code != 404:
                raise
            return False
        if (application.get("streamConfig") or {}).get("streamType") != "live":
            # Las aplicaciones "live-record" ya graban por su cuenta.
            return False

        self.create_stream_recorder(app_name=app_name)
        return True

    def stop_stream_recording(self, *, app_name, recorder_name=None, instance_name="_definst_"):
        recorder_name = recorder_name or getattr(settings, "WOWZA_RECORD_STREAM_NAME", settings.WOWZA_PUSH_PUBLISH_STREAM_NAME)
        return self.request(
            "PUT",
            self.stream_recorder_action_path(
                app_name=app_name,
                recorder_name=recorder_name,
                instance_name=instance_name,
                action="stopRecording",
            ),
        )


def validate_wowza_app_name(value):
    value = (value or "").strip()
    if not value:
        raise ValueError("Ingresa un nombre para la aplicación.")
    if len(value) > 80:
        raise ValueError("El nombre no puede superar 80 caracteres.")
    if WOWZA_APP_NAME_INVALID_CHARS_RE.search(value) or ".." in value:
        raise ValueError(WOWZA_APP_NAME_INVALID_MESSAGE)
    return value


def quote_wowza_path_segment(value):
    return quote(str(value), safe="")


def generate_wowza_publish_password(length=10):
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def wowza_publisher_payload(*, publisher_name, password):
    return {
        "publisherName": publisher_name,
        "password": password,
        "description": f"Publisher {publisher_name} creado desde MediaCMS",
    }


def wowza_has_incoming_streams(payload):
    if isinstance(payload, list):
        return bool(payload)

    if not isinstance(payload, dict):
        return False

    if payload.get("name") or payload.get("sourceIp") or payload.get("isConnected"):
        return True

    for key in ("incomingStreams", "incomingStream", "incomingStreamList", "stream", "streams", "items"):
        value = payload.get(key)
        if isinstance(value, list):
            return bool(value)
        if isinstance(value, dict) and wowza_has_incoming_streams(value):
            return True

    for value in payload.values():
        if isinstance(value, dict) and wowza_has_incoming_streams(value):
            return True

    for key, value in payload.items():
        normalized_key = str(key).lower()
        if "incoming" not in normalized_key and "stream" not in normalized_key:
            continue
        if isinstance(value, (dict, list)) and wowza_has_incoming_streams(value):
            return True

    return False


def wowza_publish_password_file():
    return settings.WOWZA_PUBLISH_PASSWORD_FILE or (
        "${com.wowza.wms.context.VHostConfigHome}/conf/"
        "${com.wowza.wms.context.Application}/publish.password"
    )


def wowza_push_publish_map_entry_payload(*, app_name=None):
    return {
        "entryName": settings.WOWZA_PUSH_PUBLISH_ENTRY_NAME,
        "profile": settings.WOWZA_PUSH_PUBLISH_PROFILE,
        "application": app_name or settings.WOWZA_PUSH_PUBLISH_APPLICATION,
        "destinationName": settings.WOWZA_PUSH_PUBLISH_DESTINATION_NAME,
        "host": settings.WOWZA_PUSH_PUBLISH_HOST,
        "streamName": settings.WOWZA_PUSH_PUBLISH_STREAM_NAME,
    }


def wowza_streaming_file_directory():
    return getattr(settings, "WOWZA_STREAMING_FILE_DIRECTORY", "/mediavms/rodeovms/live_record")


def wowza_recording_base_file(app_name, recorder_name):
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw_name = f"{app_name}_{recorder_name}_{timestamp}_{secrets.token_hex(3)}"
    normalized = re.sub(r"[^A-Za-z0-9_.-]+", "_", raw_name).strip("._")
    return normalized or f"recording_{timestamp}"


def wowza_live_application_payload(*, name, storage_user_id):
    # El grabador por segmentos ya guarda la señal: "live-record" la grabaría otra vez,
    # siempre como live.mp4, y pisaría las grabaciones de otras aplicaciones.
    record_with_stream_type = getattr(settings, "WOWZA_RECORD_ALL_INCOMING_STREAMS_ENABLED", True) and not getattr(
        settings, "WOWZA_RECORD_SEGMENT_BY_DURATION_ENABLED", True
    )
    stream_type = "live-record" if record_with_stream_type else "live"
    security_config = {
        "publishRequirePassword": True,
        "publishAuthenticationMethod": settings.WOWZA_PUBLISH_AUTH_METHOD,
        "publishPasswordFile": wowza_publish_password_file(),
    }

    return {
        "name": name,
        "appType": "Live",
        "clientStreamReadAccess": "*",
        "clientStreamWriteAccess": "*",
        "description": f"App {name} creada desde MediaCMS",
        "streamConfig": {
            "streamType": stream_type,
            "storageDir": wowza_streaming_file_directory(),
            "liveStreamPacketizer": [
                "cupertinostreamingpacketizer",
                "sanjosestreamingpacketizer",
                "smoothstreamingpacketizer",
            ],
        },
        "httpCORSHeadersEnabled": True,
        "httpStreamers": ["cupertinostreaming"],
        "securityConfig": security_config,
    }


def wowza_advanced_settings_payload(schedule_id):
    publish_password_file = wowza_publish_password_file()
    advanced_settings = [
        {
            "enabled": True,
            "canRemove": True,
            "name": "streamPublisherSmilFile",
            "value": f"streamschedule-{schedule_id}.smil",
            "type": "String",
            "section": "/Root/Application",
        },
        {
            "enabled": True,
            "canRemove": True,
            "name": "securityPublishPasswordFile",
            "value": publish_password_file,
            "type": "String",
            "section": "/Root/Application",
        },
        {
            "enabled": True,
            "canRemove": True,
            "name": "rtmpEncoderAuthenticateFile",
            "value": publish_password_file,
            "type": "String",
            "section": "/Root/Application",
        },
        {
            "enabled": True,
            "canRemove": True,
            "name": "pushPublishDebug",
            "value": True,
            "type": "Boolean",
            "section": "/Root/Application",
        },
        {
            "enabled": True,
            "canRemove": True,
            "name": "bufferSeekIO",
            "value": True,
            "type": "Boolean",
            "section": "/Root/Application/MediaReader",
        },
        {
            "enabled": True,
            "canRemove": True,
            "name": "pushPublishMapPath",
            "value": "${com.wowza.wms.context.VHostConfigHome}/conf/${com.wowza.wms.context.Application}/PushPublishMap.txt",
            "type": "String",
            "section": "/Root/Application",
        },
    ]

    if getattr(settings, "WOWZA_SECURE_TOKEN_ENABLED", True):
        advanced_settings.extend(wowza_secure_token_advanced_settings())

    if getattr(settings, "WOWZA_RECORD_SEGMENT_BY_DURATION_ENABLED", True):
        advanced_settings.extend(wowza_stream_recorder_advanced_settings())

    return {
        "modules": [
            {
                "order": 0,
                "name": "base",
                "description": "Base",
                "class": "com.wowza.wms.module.ModuleCore",
            },
            {
                "order": 1,
                "name": "ModuleCoreSecurity",
                "description": "Core Security",
                "class": "com.wowza.wms.security.ModuleCoreSecurity",
            },
            {
                "order": 2,
                "name": "logging",
                "description": "Client Logging",
                "class": "com.wowza.wms.module.ModuleClientLogging",
            },
            {
                "order": 3,
                "name": "flvplayback",
                "description": "FLVPlayback",
                "class": "com.wowza.wms.module.ModuleFLVPlayback",
            },
            {
                "order": 4,
                "name": "streamPublisher",
                "description": "Schedules streams and playlists.",
                "class": "com.wowza.wms.plugin.streampublisher.ModuleStreamPublisher",
            },
            {
                "order": 5,
                "name": "modulePushPublish",
                "description": "ModulePushPublish enable StreamTarget.",
                "class": "com.wowza.wms.pushpublish.module.ModulePushPublish",
            },
        ],
        "advancedSettings": advanced_settings,
    }


def wowza_secure_token_advanced_settings():
    return [
        {
            "enabled": True,
            "canRemove": True,
            "name": "securitySecureTokenVersion",
            "value": 2,
            "type": "Integer",
            "section": "/Root/Application",
        },
        {
            "enabled": True,
            "canRemove": True,
            "name": "securitySecureTokenSharedSecret",
            "value": settings.WOWZA_LIVE_SECRET,
            "type": "String",
            "section": "/Root/Application",
        },
        {
            "enabled": True,
            "canRemove": True,
            "name": "securitySecureTokenHashAlgorithm",
            "value": settings.WOWZA_SECURE_TOKEN_HASH_ALGORITHM,
            "type": "String",
            "section": "/Root/Application",
        },
        {
            "enabled": True,
            "canRemove": True,
            "name": "securitySecureTokenQueryParametersPrefix",
            "value": settings.WOWZA_TOKEN_NAME,
            "type": "String",
            "section": "/Root/Application",
        },
    ]


def wowza_stream_recorder_advanced_settings():
    segment_duration_seconds = max(int(getattr(settings, "WOWZA_RECORD_SEGMENT_DURATION_SECONDS", 900)), 10)
    return [
        {
            "enabled": True,
            "canRemove": True,
            "name": "streamRecorderSegmentationType",
            "value": "duration",
            "type": "String",
            "section": "/Root/Application/StreamRecorder",
        },
        {
            "enabled": True,
            "canRemove": True,
            "name": "streamRecorderSegmentDuration",
            "value": segment_duration_seconds * 1000,
            "type": "Long",
            "section": "/Root/Application/StreamRecorder",
        },
        {
            "enabled": True,
            "canRemove": True,
            "name": "streamRecorderFileFormat",
            "value": "mp4",
            "type": "String",
            "section": "/Root/Application/StreamRecorder",
        },
        {
            "enabled": True,
            "canRemove": True,
            "name": "streamRecorderVersioningOption",
            "value": "version",
            "type": "String",
            "section": "/Root/Application/StreamRecorder",
        },
        {
            "enabled": True,
            "canRemove": True,
            "name": "streamRecorderFileVersionTemplate",
            "value": "${SourceStreamName}_${RecordingStartTime}_${SegmentNumber}",
            "type": "String",
            "section": "/Root/Application/StreamRecorder",
        },
        {
            "enabled": True,
            "canRemove": True,
            "name": "streamRecorderStartOnKeyFrame",
            "value": True,
            "type": "Boolean",
            "section": "/Root/Application/StreamRecorder",
        },
        {
            "enabled": True,
            "canRemove": True,
            "name": "streamRecorderRecordData",
            "value": True,
            "type": "Boolean",
            "section": "/Root/Application/StreamRecorder",
        },
    ]


def wowza_stream_recorder_payload(*, app_name, recorder_name, instance_name="_definst_"):
    segment_duration_seconds = max(int(getattr(settings, "WOWZA_RECORD_SEGMENT_DURATION_SECONDS", 900)), 10)
    base_file = wowza_recording_base_file(app_name, recorder_name)
    return {
        "instanceName": instance_name,
        "fileVersionDelegateName": "com.wowza.wms.livestreamrecord.manager.StreamRecorderFileVersionDelegate",
        "serverName": "",
        "recorderName": recorder_name,
        "currentSize": 0,
        "segmentSchedule": "",
        "startOnKeyFrame": True,
        "outputPath": wowza_streaming_file_directory(),
        "currentFile": "",
        "recordData": True,
        "applicationName": app_name,
        "moveFirstVideoFrameToZero": True,
        "recorderErrorString": "",
        "segmentSize": 0,
        "defaultRecorder": False,
        "splitOnTcDiscontinuity": False,
        "version": "",
        "baseFile": base_file,
        "segmentDuration": segment_duration_seconds * 1000,
        "recordingStartTime": "",
        # La hora de inicio evita que una transmisión nueva pise los archivos de la anterior.
        "fileTemplate": f"{app_name}_${{SourceStreamName}}_${{RecordingStartTime}}_${{SegmentNumber}}",
        "backBufferTime": 0,
        "segmentationType": "SegmentByDuration",
        "currentDuration": 0,
        "fileFormat": "mp4",
        "recorderState": "",
        "option": "Version existing file",
    }

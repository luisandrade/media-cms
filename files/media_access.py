"""Control de acceso a los archivos servidos por nginx bajo /media/.

nginx consulta `media_auth` (auth_request) antes de entregar cada archivo.
"""
import posixpath

from django.conf import settings
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt

from .methods import is_mediacms_editor
from .models import Encoding, Media, Subtitle

# Sin contenido protegido: avatares y banners
PUBLIC_PREFIXES = ("userlogos/",)
# Imágenes de los listados: cualquier persona que pueda entrar al portal
PORTAL_PREFIXES = ("original/thumbnails/", "original/categories/", "original/wowza/posters/")


def _media_for_path(path):
    if path.startswith("original/subtitles/"):
        return Media.objects.filter(id__in=Subtitle.objects.filter(subtitle_file=path).values("media_id"))
    if path.startswith("encoded/"):
        return Media.objects.filter(id__in=Encoding.objects.filter(media_file=path).values("media_id"))
    if path.startswith("hls/"):
        folder = path.split("/")[1]
        return Media.objects.filter(hls_file__startswith=f"{settings.HLS_DIR}{folder}/") if folder else Media.objects.none()
    return Media.objects.filter(media_file=path)


def user_can_access_media_path(user, path):
    """`path` es relativo a MEDIA_ROOT. Lo que no se reconoce queda solo para editores."""
    if not path or path != posixpath.normpath(path) or path.startswith(("/", "..")):
        return False
    if path.startswith(PUBLIC_PREFIXES):
        return True
    if not user.is_authenticated and getattr(settings, "GLOBAL_LOGIN_REQUIRED", False):
        return False
    if path.startswith(PORTAL_PREFIXES) or is_mediacms_editor(user):
        return True

    from .views import _user_has_media_access

    for media in _media_for_path(path).select_related("user"):
        if media.user == user:
            return True
        if media.state != "private" and _user_has_media_access(user):
            return True
    return False


@csrf_exempt
def media_auth(request):
    # MEDIA_AUTH_PATH lo define nginx; un cliente solo puede enviar variables HTTP_*
    uri = request.META.get("MEDIA_AUTH_PATH", "")
    try:
        uri = uri.encode("latin-1").decode("utf-8")
    except UnicodeError:
        return HttpResponse(status=403)
    if uri.startswith(settings.MEDIA_URL) and user_can_access_media_path(request.user, uri[len(settings.MEDIA_URL):]):
        return HttpResponse(status=204)
    return HttpResponse(status=403)

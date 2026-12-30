from django.db import migrations

LANGUAGES = [("es", "Español"), ("en", "Inglés"), ("pt", "Portugués"), ("fr", "Francés"), ("de", "Alemán"), ("it", "Italiano")]


def add_languages(apps, schema_editor):
    Language = apps.get_model("files", "Language")
    # Respeta los idiomas que ya haya configurado cada instalación
    if not Language.objects.exists():
        Language.objects.bulk_create(Language(code=code, title=title) for code, title in LANGUAGES)


class Migration(migrations.Migration):
    dependencies = [("files", "0016_wowzaapplication_recording_enabled")]

    operations = [migrations.RunPython(add_languages, migrations.RunPython.noop)]

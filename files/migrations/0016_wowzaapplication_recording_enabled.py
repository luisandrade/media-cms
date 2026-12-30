from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("files", "0015_wowzaapplication_stream_metadata"),
    ]

    operations = [
        migrations.AddField(
            model_name="wowzaapplication",
            name="recording_enabled",
            field=models.BooleanField(default=True),
        ),
    ]

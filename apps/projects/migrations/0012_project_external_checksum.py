from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("projects", "0011_project_external_id"),
    ]

    operations = [
        migrations.AddField(
            model_name="project",
            name="external_checksum",
            field=models.CharField(blank=True, default="", max_length=64),
        ),
    ]

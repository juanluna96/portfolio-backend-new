from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("projects", "0012_project_external_checksum"),
    ]

    operations = [
        migrations.AddField(
            model_name="project",
            name="niche",
            field=models.CharField(
                blank=True,
                choices=[
                    ("food", "Food & beverage"),
                    ("retail", "Retail & fashion"),
                    ("health", "Health"),
                    ("education", "Education"),
                    ("finance", "Finance"),
                    ("legal", "Legal"),
                    ("real_estate", "Real estate"),
                    ("business", "Business services"),
                    ("media", "Media & content"),
                    ("productivity", "Productivity & tools"),
                    ("entertainment", "Games & entertainment"),
                ],
                db_index=True,
                default="",
                max_length=20,
            ),
        ),
    ]

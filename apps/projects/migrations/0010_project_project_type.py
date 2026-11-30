from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('projects', '0009_alter_project_language'),
    ]

    operations = [
        migrations.AddField(
            model_name='project',
            name='project_type',
            field=models.CharField(
                choices=[
                    ('web_app', 'Web app'),
                    ('landing', 'Landing page'),
                    ('game', 'Game'),
                    ('interactive', 'Interactive experience'),
                ],
                default='web_app',
                max_length=20,
            ),
        ),
    ]

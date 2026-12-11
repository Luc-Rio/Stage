from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("interventions", "0009_materiel_client_email_installe_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="ticket",
            name="photo_installation",
            field=models.ImageField(
                blank=True,
                null=True,
                upload_to="tickets/installations/",
                verbose_name="Photo de confirmation d'installation",
            ),
        ),
        migrations.RemoveField(
            model_name="ticket",
            name="disponible_tout_de_suite",
        ),
    ]

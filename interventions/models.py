from django.db import models

class Ticket(models.Model):
    class TypeIntervention(models.TextChoices):
        INSTALLATION = "INSTALLATION", "Installation"
        DEPANNAGE = "DEPANNAGE", "Dépannage"
        DESINSTALLATION = "DESINSTALLATION", "Désinstallation"
        FORMATION = "FORMATION", "Formation"
        ADMINISTRATIF = "ADMINISTRATIF", "Demande administrative"

    class StatutClient(models.TextChoices):
        EN_ATTENTE = "EN_ATTENTE", "En attente"
        EN_COURS = "EN_COURS", "En cours"
        VALIDE = "VALIDE", "Valider"

    statut_client = models.CharField(
        max_length=20,
        choices=StatutClient.choices,
        default=StatutClient.EN_ATTENTE,
    )
    date_validation_client = models.DateTimeField(null=True, blank=True)
    client_nom = models.CharField(max_length=150)
    type_intervention = models.CharField(
        max_length=20,
        choices=TypeIntervention.choices,
        default=TypeIntervention.INSTALLATION,
    )
    description = models.TextField(blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_souhaitee = models.DateField(null=True, blank=True)
    intervalle_heure = models.CharField(max_length=100, blank=True)
    disponible_tout_de_suite = models.BooleanField(default=False)
    lieu_intervention = models.CharField(max_length=255, blank=True)
    numero_vehicule = models.CharField(max_length=100, blank=True)
    telephone_contact = models.CharField(max_length=50, blank=True)

    class StatutTechnique(models.TextChoices):
        A_ASSIGNER = "A_ASSIGNER", "À assigner"
        EN_ATTENTE_ACCEPTATION = "EN_ATTENTE_ACCEPTATION", "En attente d'acceptation"
        EN_COURS = "EN_COURS", "En cours"
        CONTRE_ASSIGNE = "CONTRE_ASSIGNE", "Contre assigné"
        EN_ATTENTE_CLOTURE = "EN_ATTENTE_CLOTURE", "En attente de validation et clôture"
        CLOTURE = "CLOTURE", "Clôturée"

    technicien_nom = models.CharField(max_length=150, blank=True)
    statut_technique = models.CharField(
        max_length=30,
        choices=StatutTechnique.choices,
        default=StatutTechnique.A_ASSIGNER,
    )
    date_acceptation = models.DateTimeField(null=True, blank=True)
    date_cloture = models.DateTimeField(null=True, blank=True)
    def __str__(self):
        return f"Ticket #{self.id} - {self.client_nom}"

    def get_all_fields(self):
        items = []
        exclus = {"id", "statut_client", "statut_technique", "technicien_nom"}

        for field in self._meta.fields:
            if field.name in exclus:
                continue

            display_method = getattr(self, f"get_{field.name}_display", None)
            value = display_method() if callable(display_method) else getattr(self, field.name)

            if value is None or value == "":
                value = "—"
            elif isinstance(value, bool):
                value = "Oui" if value else "Non"

            items.append((field.verbose_name, value))

        return items


class Technicien(models.Model):
    identification = models.CharField(max_length=50, unique=True)
    mail = models.EmailField(unique=True)
    password = models.CharField(max_length=128)
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    cin = models.CharField(max_length=30, unique=True)
    adresse = models.CharField(max_length=255)
    contact = models.CharField(max_length=30)
    photo = models.ImageField(upload_to="techniciens/photos/", blank=True, null=True)
    date_embauche = models.DateField()

    class Meta:
        ordering = ["nom", "prenom"]

    def __str__(self):
        return f"{self.identification} - {self.nom} {self.prenom}"
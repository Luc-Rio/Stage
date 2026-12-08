from io import BytesIO
import qrcode
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import models
from django.utils import timezone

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

class CarteSIM(models.Model):
    class StatutSIM(models.TextChoices):
        DISPONIBLE = "DISPONIBLE", "Disponible"
        ATTRIBUE = "ATTRIBUE", "Attribué"
        A_RECUPERER = "A_RECUPERER", "À récupérer"

    date_enregistrement = models.DateTimeField(auto_now_add=True)
    numero_sim = models.CharField(max_length=50, unique=True)
    statut = models.CharField(
        max_length=20,
        choices=StatutSIM.choices,
        default=StatutSIM.DISPONIBLE,
    )

    class Meta:
        ordering = ["-date_enregistrement"]

    def __str__(self):
        return f"{self.numero_sim} ({self.get_statut_display()})"


class Materiel(models.Model):
    class StatutMateriel(models.TextChoices):
        EN_STOCK = "EN_STOCK", "En stock"
        READY_TO_USE = "READY_TO_USE", "Ready to Use"
        ASSIGNE = "ASSIGNE", "Assigné"
        CONTRE_ASSIGNE = "CONTRE_ASSIGNE", "Contre assigné"
        INSTALLE = "INSTALLE", "Installé"
        EN_ATTENTE_RETOUR = "EN_ATTENTE_RETOUR", "En attente retour de stock"
        HORS_SERVICE = "HORS_SERVICE", "Hors service"
        VENDU = "VENDU", "Vendu"
        NON_RESTITUE = "NON_RESTITUE", "Non restitué"

    date_ajout = models.DateTimeField(auto_now_add=True)
    type_materiel = models.CharField(max_length=100)
    imei = models.CharField(max_length=50, unique=True, null=True, blank=True)
    numero_serie = models.CharField(max_length=50, unique=True, null=True, blank=True)
    qr_code = models.ImageField(upload_to="materiels/qrcodes/", blank=True, null=True)
    sim_card = models.OneToOneField(
        CarteSIM,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="materiel",
    )
    statut = models.CharField(
        max_length=25,
        choices=StatutMateriel.choices,
        default=StatutMateriel.EN_STOCK,
    )

    class Meta:
        ordering = ["-date_ajout"]

    @property
    def identifiant_unique(self):
        if self.imei and self.numero_serie:
            return f"IMEI:{self.imei} | SN:{self.numero_serie}"
        return self.imei or self.numero_serie or ""

    def clean(self):
        # 1. Au moins IMEI ou Numéro de série obligatoire
        if not self.imei and not self.numero_serie:
            raise ValidationError(
                "Veuillez renseigner au moins un IMEI ou un Numéro de série."
            )

        # 2. Règle SIM CARD vs Statut
        if self.statut == self.StatutMateriel.EN_STOCK and self.sim_card is not None:
            raise ValidationError(
                "La carte SIM dédiée doit être vide (NULL) lorsque le statut est 'En stock'."
            )
        if self.statut == self.StatutMateriel.READY_TO_USE and self.sim_card is None:
            raise ValidationError(
                "Une carte SIM dédiée est obligatoire lorsque le statut est 'Ready to Use'."
            )

    def save(self, *args, **kwargs):
        # Normaliser les chaînes vides en None pour l'unicité SQLite
        if not self.imei:
            self.imei = None
        if not self.numero_serie:
            self.numero_serie = None

        # Si statut En stock, forcer sim_card à None
        if self.statut == self.StatutMateriel.EN_STOCK:
            self.sim_card = None

        # Mémoriser l'ancienne SIM si modification pour libérer son statut si besoin
        ancienne_sim = None
        if self.pk:
            ancien = Materiel.objects.filter(pk=self.pk).first()
            if ancien and ancien.sim_card and ancien.sim_card != self.sim_card:
                ancienne_sim = ancien.sim_card

        # Générer automatiquement le QR Code lié à l'identifiant unique
        contenu_qr = self.identifiant_unique
        if contenu_qr:
            img = qrcode.make(contenu_qr)
            buffer = BytesIO()
            img.save(buffer, format="PNG")
            nom_fichier = f"qr_{self.imei or self.numero_serie}.png"
            self.qr_code.save(nom_fichier, ContentFile(buffer.getvalue()), save=False)

        super().save(*args, **kwargs)

        # Mettre à jour automatiquement le statut de la SIM liée
        if self.sim_card and self.sim_card.statut != CarteSIM.StatutSIM.ATTRIBUE:
            self.sim_card.statut = CarteSIM.StatutSIM.ATTRIBUE
            self.sim_card.save(update_fields=["statut"])

        if ancienne_sim and ancienne_sim.statut == CarteSIM.StatutSIM.ATTRIBUE:
            ancienne_sim.statut = CarteSIM.StatutSIM.DISPONIBLE
            ancienne_sim.save(update_fields=["statut"])

    def __str__(self):
        return f"{self.type_materiel} ({self.identifiant_unique}) - {self.get_statut_display()}"
    def attribuer_sim(self, sim):
        if sim.statut != CarteSIM.StatutSIM.DISPONIBLE and self.sim_card_id != sim.pk:
            raise ValidationError("Cette carte SIM n'est pas disponible.")

        ancienne_sim = self.sim_card
        self.sim_card = sim
        self.statut = self.StatutMateriel.READY_TO_USE
        self.save()

        sim.statut = CarteSIM.StatutSIM.ATTRIBUE
        sim.save(update_fields=["statut"])

        if ancienne_sim and ancienne_sim.pk != sim.pk and ancienne_sim.statut == CarteSIM.StatutSIM.ATTRIBUE:
            ancienne_sim.statut = CarteSIM.StatutSIM.DISPONIBLE
            ancienne_sim.save(update_fields=["statut"])
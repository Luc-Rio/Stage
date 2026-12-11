from django import forms
from django.contrib.auth.hashers import make_password
from .models import CarteSIM, Materiel, Technicien, Ticket


INTERVALLES_HEURE = [
    ("", "— Choisir un créneau —"),
    ("08h00 - 10h00", "08h00 - 10h00"),
    ("10h00 - 12h00", "10h00 - 12h00"),
    ("12h00 - 14h00", "12h00 - 14h00"),
    ("14h00 - 16h00", "14h00 - 16h00"),
    ("16h00 - 18h00", "16h00 - 18h00"),
    ("18h00 - 20h00", "18h00 - 20h00"),
    ("Toute la journée", "Toute la journée"),
]


class TicketCreateForm(forms.ModelForm):
    intervalle_heure = forms.ChoiceField(
        choices=INTERVALLES_HEURE,
        required=False,
        label="Créneau horaire souhaité",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = Ticket
        fields = [
            "client_nom",
            "type_intervention",
            "date_souhaitee",
            "intervalle_heure",
            "lieu_intervention",
            "numero_vehicule",
            "telephone_contact",
            "description",
        ]
        labels = {
            "client_nom": "Nom / Société",
            "type_intervention": "Type d'intervention",
            "date_souhaitee": "Date souhaitée",
            "lieu_intervention": "Lieu d'intervention",
            "numero_vehicule": "N° véhicule",
            "telephone_contact": "Téléphone de contact",
            "description": "Description / détails",
        }
        widgets = {
            "client_nom": forms.TextInput(attrs={"placeholder": "Nom du client ou société"}),
            "date_souhaitee": forms.DateInput(attrs={"type": "date"}),
            "lieu_intervention": forms.TextInput(attrs={"placeholder": "Adresse complète"}),
            "numero_vehicule": forms.TextInput(attrs={"placeholder": "Ex: 1234 AB 56"}),
            "telephone_contact": forms.TextInput(attrs={"placeholder": "06 XX XX XX XX", "type": "tel"}),
            "description": forms.Textarea(attrs={"rows": 3, "placeholder": "Précisez le besoin…"}),
        }


class TicketAssignForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["technicien_nom", "statut_technique"]
        labels = {
            "technicien_nom": "Technicien à assigner",
            "statut_technique": "État technique",
        }


class TechnicienCreateForm(forms.ModelForm):
    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(attrs={"placeholder": "Mot de passe"}),
    )

    class Meta:
        model = Technicien
        fields = [
            "identification",
            "mail",
            "password",
            "nom",
            "prenom",
            "cin",
            "adresse",
            "contact",
            "photo",
            "date_embauche",
        ]
        labels = {
            "identification": "Identification",
            "mail": "Email",
            "nom": "Nom",
            "prenom": "Prénom",
            "cin": "CIN",
            "adresse": "Adresse",
            "contact": "Contact",
            "photo": "Photo",
            "date_embauche": "Date d'embauche",
        }
        widgets = {
            "date_embauche": forms.DateInput(attrs={"type": "date"}),
        }

    def save(self, commit=True):
        technicien = super().save(commit=False)
        technicien.password = make_password(self.cleaned_data["password"])
        if commit:
            technicien.save()
        return technicien


class CarteSIMCreateForm(forms.ModelForm):
    class Meta:
        model = CarteSIM
        fields = ["numero_sim", "statut"]
        labels = {
            "numero_sim": "Numéro SIM",
            "statut": "Statut",
        }
        widgets = {
            "numero_sim": forms.TextInput(attrs={"placeholder": "Ex: 2126XXXXXXXX"}),
        }


class MaterielCreateForm(forms.ModelForm):
    class Meta:
        model = Materiel
        fields = [
            "type_materiel",
            "imei",
            "numero_serie",
            "statut",
            "sim_card",
        ]
        labels = {
            "type_materiel": "Type de matériel",
            "imei": "IMEI",
            "numero_serie": "Numéro de série",
            "statut": "Statut",
            "sim_card": "SIM CARD dédiée",
        }
        widgets = {
            "type_materiel": forms.TextInput(attrs={"list": "types-materiel-list", "placeholder": "Ex: Traceur GPS"}),
            "imei": forms.TextInput(attrs={"placeholder": "IMEI (optionnel si SN)"}),
            "numero_serie": forms.TextInput(attrs={"placeholder": "N° série (optionnel si IMEI)"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        queryset_sim = CarteSIM.objects.filter(statut=CarteSIM.StatutSIM.DISPONIBLE)
        if self.instance and self.instance.pk and self.instance.sim_card_id:
            queryset_sim = queryset_sim | CarteSIM.objects.filter(pk=self.instance.sim_card_id)
        self.fields["sim_card"].queryset = queryset_sim.distinct()
        self.fields["sim_card"].required = False

    def clean(self):
        cleaned_data = super().clean()
        imei = (cleaned_data.get("imei") or "").strip()
        numero_serie = (cleaned_data.get("numero_serie") or "").strip()
        statut = cleaned_data.get("statut")
        sim_card = cleaned_data.get("sim_card")

        cleaned_data["imei"] = imei or None
        cleaned_data["numero_serie"] = numero_serie or None

        if not imei and not numero_serie:
            raise forms.ValidationError(
                "Veuillez renseigner au moins un IMEI ou un Numéro de série."
            )

        if statut == Materiel.StatutMateriel.EN_STOCK and sim_card is not None:
            raise forms.ValidationError(
                "La carte SIM dédiée doit être vide lorsque le statut est 'En stock'."
            )

        if statut == Materiel.StatutMateriel.READY_TO_USE and sim_card is None:
            raise forms.ValidationError(
                "Une carte SIM dédiée est obligatoire lorsque le statut est 'Ready to Use'."
            )

        return cleaned_data

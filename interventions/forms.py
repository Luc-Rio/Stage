from django import forms
from django.contrib.auth.hashers import make_password
from .models import CarteSIM, Materiel, Technicien, Ticket


class TicketCreateForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = [
            "client_nom",
            "type_intervention",
            "date_souhaitee",
            "intervalle_heure",
            "disponible_tout_de_suite",
            "lieu_intervention",
            "numero_vehicule",
            "telephone_contact",
            "description",
        ]
        widgets = {
            "date_souhaitee": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }
# Permet au tech-admin de saisir/choisir le technicien et de définir l'état technique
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
        label="Password",
        widget=forms.PasswordInput(),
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
            "mail": "Mail",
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
            "type_materiel": forms.TextInput(attrs={"list": "types-materiel-list"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Proposer les SIM disponibles ou déjà liées à l'instance en cours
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
                "La carte SIM dédiée doit être vide (NULL) lorsque le statut est 'En stock'."
            )

        if statut == Materiel.StatutMateriel.READY_TO_USE and sim_card is None:
            raise forms.ValidationError(
                "Une carte SIM dédiée est obligatoire lorsque le statut est 'Ready to Use'."
            )

        return cleaned_data
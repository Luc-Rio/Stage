from django import forms
from django.contrib.auth.hashers import make_password
from .models import Technicien, Ticket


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

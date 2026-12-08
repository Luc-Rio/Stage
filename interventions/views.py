from django.shortcuts import render

from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import TechnicienCreateForm
from .models import Technicien, Ticket
from .forms import TicketAssignForm, TicketCreateForm


def ticket_create_and_list(request):
    if request.method == "POST":
        form = TicketCreateForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("ticket_create_and_list")
    else:
        form = TicketCreateForm()

    tickets = Ticket.objects.all()
    tickets_assignes = Ticket.objects.exclude(technicien_nom="")
    techniciens = Technicien.objects.all()
    tech_form = TechnicienCreateForm()
    return render(
        request,
        "interventions/tickets.html",
        {
            "form": form,
            "tickets": tickets,
            "tickets_assignes": tickets_assignes,
            "techniciens": techniciens,
            "tech_form": tech_form,
        },
    )

def ticket_update_statut(request, ticket_id, nouveau_statut):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    statuts_autorises = {
        Ticket.StatutClient.EN_ATTENTE,
        Ticket.StatutClient.EN_COURS,
        Ticket.StatutClient.VALIDE,
    }

    if request.method == "POST" and nouveau_statut in statuts_autorises:
        ticket.statut_client = nouveau_statut
        if nouveau_statut == Ticket.StatutClient.VALIDE:
            ticket.date_validation_client = timezone.now()
        ticket.save()

    return redirect("ticket_create_and_list")

def ticket_assigner_technicien(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)

    if request.method == "POST":
        form = TicketAssignForm(request.POST, instance=ticket)
        if form.is_valid():
            ticket_modifie = form.save(commit=False)
            if ticket_modifie.technicien_nom.strip():
                if ticket_modifie.statut_technique == Ticket.StatutTechnique.A_ASSIGNER:
                    ticket_modifie.statut_technique = (
                        Ticket.StatutTechnique.EN_ATTENTE_ACCEPTATION
                    )
                ticket_modifie.statut_client = Ticket.StatutClient.EN_COURS
            ticket_modifie.save()
    return redirect("ticket_create_and_list")

def ticket_technicien_statut(request, ticket_id, nouvel_etat):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    etats_autorises = {
        Ticket.StatutTechnique.EN_COURS,
        Ticket.StatutTechnique.CONTRE_ASSIGNE,
        Ticket.StatutTechnique.EN_ATTENTE_CLOTURE,
        Ticket.StatutTechnique.CLOTURE,
    }

    if request.method == "POST" and nouvel_etat in etats_autorises:
        ticket.statut_technique = nouvel_etat
        if nouvel_etat == Ticket.StatutTechnique.EN_COURS and not ticket.date_acceptation:
            ticket.date_acceptation = timezone.now()
        elif nouvel_etat == Ticket.StatutTechnique.CLOTURE:
            ticket.date_cloture = timezone.now()
        ticket.save()

    return redirect("ticket_create_and_list")

def technicien_create(request):
    if request.method == "POST":
        tech_form = TechnicienCreateForm(request.POST, request.FILES)
        if tech_form.is_valid():
            tech_form.save()
    return redirect("ticket_create_and_list")
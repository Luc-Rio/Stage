from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import (
    CarteSIMCreateForm,
    MaterielCreateForm,
    TechnicienCreateForm,
    TicketAssignForm,
    TicketCreateForm,
)
from .models import CarteSIM, Materiel, Technicien, Ticket


def ticket_create_and_list(request):
    if request.method == "POST":
        form = TicketCreateForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("ticket_create_and_list")
    else:
        form = TicketCreateForm()

    tickets = Ticket.objects.all()
    tickets_assignes = Ticket.objects.exclude(technicien_nom="").exclude(
        statut_technique=Ticket.StatutTechnique.CLOTURE
    )
    techniciens = Technicien.objects.all()
    sims = CarteSIM.objects.all()
    materiels = Materiel.objects.select_related("sim_card", "technicien_assigne").all()
    materiels_assignes_tech = Materiel.objects.select_related(
        "sim_card", "technicien_assigne"
    ).filter(
        statut__in=[
            Materiel.StatutMateriel.ASSIGNE,
            Materiel.StatutMateriel.CONTRE_ASSIGNE,
        ]
    )
    materiels_contre_assignes = Materiel.objects.select_related(
        "sim_card", "technicien_assigne"
    ).filter(statut=Materiel.StatutMateriel.CONTRE_ASSIGNE)

    types_materiel = (
        Materiel.objects.exclude(type_materiel="")
        .values_list("type_materiel", flat=True)
        .distinct()
        .order_by("type_materiel")
    )

    tech_form = TechnicienCreateForm()
    sim_form = CarteSIMCreateForm()
    materiel_form = MaterielCreateForm()

    sims_par_statut = []
    for code, label in CarteSIM.StatutSIM.choices:
        items = [sim for sim in sims if sim.statut == code]
        sims_par_statut.append({
            "code": code,
            "label": label,
            "count": len(items),
            "items": items,
        })

    tickets_par_statut_admin = []
    for code, label in Ticket.StatutTechnique.choices:
        items = [t for t in tickets if t.statut_technique == code]
        tickets_par_statut_admin.append({
            "code": code,
            "label": label,
            "count": len(items),
            "items": items,
        })

    tickets_par_statut_tech = []
    for code, label in Ticket.StatutTechnique.choices:
        if code == Ticket.StatutTechnique.CLOTURE:
            continue
        items = [t for t in tickets_assignes if t.statut_technique == code]
        tickets_par_statut_tech.append({
            "code": code,
            "label": label,
            "count": len(items),
            "items": items,
        })

    materiels_par_statut = []
    for code, label in Materiel.StatutMateriel.choices:
        items = [mat for mat in materiels if mat.statut == code]
        materiels_par_statut.append({
            "code": code,
            "label": label,
            "count": len(items),
            "items": items,
        })

    return render(
        request,
        "interventions/tickets.html",
        {
            "form": form,
            "tickets": tickets,
            "tickets_assignes": tickets_assignes,
            "techniciens": techniciens,
            "sims": sims,
            "materiels": materiels,
            "types_materiel": types_materiel,
            "tech_form": tech_form,
            "sim_form": sim_form,
            "materiel_form": materiel_form,
            "materiels_assignes_tech": materiels_assignes_tech,
            "materiels_contre_assignes": materiels_contre_assignes,
            "sims_par_statut": sims_par_statut,
            "materiels_par_statut": materiels_par_statut,
            "tickets_par_statut_admin": tickets_par_statut_admin,
            "tickets_par_statut_tech": tickets_par_statut_tech,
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
        else:
            nom_tech = (request.POST.get("technicien_nom") or "").strip()
            if not nom_tech:
                return redirect("ticket_create_and_list")
            ticket.technicien_nom = nom_tech
            ticket_modifie = ticket

        if ticket_modifie.technicien_nom and ticket_modifie.technicien_nom.strip():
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
        est_installation = "INSTALL" in str(
            getattr(ticket, "type_intervention", "")
        ).upper()

        if nouvel_etat == Ticket.StatutTechnique.CONTRE_ASSIGNE and est_installation:
            materiels_ids = request.POST.getlist("materiels_installation")
            if not materiels_ids:
                return redirect("ticket_create_and_list")
            materiels_valides = Materiel.objects.filter(
                id__in=materiels_ids,
                statut=Materiel.StatutMateriel.CONTRE_ASSIGNE,
            )
            if not materiels_valides.exists():
                return redirect("ticket_create_and_list")
            ticket.materiels_installation.set(materiels_valides)

        ticket.statut_technique = nouvel_etat
        if nouvel_etat == Ticket.StatutTechnique.EN_COURS and not ticket.date_acceptation:
            ticket.date_acceptation = timezone.now()
        elif nouvel_etat == Ticket.StatutTechnique.CLOTURE:
            ticket.date_cloture = timezone.now()
            ticket.marquer_materiels_installes()
        ticket.save()

    return redirect("ticket_create_and_list")


def technicien_create(request):
    if request.method == "POST":
        tech_form = TechnicienCreateForm(request.POST, request.FILES)
        if tech_form.is_valid():
            tech_form.save()
    return redirect("ticket_create_and_list")


def sim_create(request):
    if request.method == "POST":
        sim_form = CarteSIMCreateForm(request.POST)
        if sim_form.is_valid():
            sim_form.save()
    return redirect("ticket_create_and_list")


def materiel_create(request):
    if request.method == "POST":
        materiel_form = MaterielCreateForm(request.POST)
        if materiel_form.is_valid():
            materiel_form.save()
    return redirect("ticket_create_and_list")


def materiel_attribuer_sim(request, materiel_id):
    materiel = get_object_or_404(Materiel, id=materiel_id)
    if request.method == "POST":
        sim_id = request.POST.get("sim_id")
        if sim_id:
            sim = get_object_or_404(CarteSIM, id=sim_id)
            try:
                materiel.attribuer_sim(sim)
            except ValidationError:
                pass
    return redirect("ticket_create_and_list")


def materiel_assigner_technicien(request, materiel_id):
    materiel = get_object_or_404(Materiel, id=materiel_id)
    if request.method == "POST":
        technicien_id = request.POST.get("technicien_id")
        if technicien_id:
            technicien = get_object_or_404(Technicien, id=technicien_id)
            try:
                materiel.assigner_technicien(technicien)
            except ValidationError:
                pass
    return redirect("ticket_create_and_list")


def materiel_contre_assigner(request, materiel_id):
    materiel = get_object_or_404(Materiel, id=materiel_id)
    if request.method == "POST":
        try:
            materiel.confirmer_reception()
        except ValidationError:
            pass
    return redirect("ticket_create_and_list")


def materiel_annuler_assignation(request, materiel_id):
    materiel = get_object_or_404(Materiel, id=materiel_id)
    if request.method == "POST":
        try:
            materiel.annuler_assignation()
        except ValidationError:
            pass
    return redirect("ticket_create_and_list")


def ticket_lier_materiel(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    if request.method == "POST":
        materiel_id = request.POST.get("materiel_id")
        remplacement = request.POST.get("remplacement") == "1"
        if materiel_id:
            mat = get_object_or_404(Materiel, id=materiel_id)
            ticket.lier_materiel(mat, remplacement=remplacement)
    return redirect("ticket_create_and_list")

def ticket_cloturer_admin(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    if request.method == "POST":
        ticket.statut_technique = Ticket.StatutTechnique.CLOTURE
        if not ticket.date_cloture:
            ticket.date_cloture = timezone.now()
        ticket.marquer_materiels_installes()
        ticket.save()
    return redirect("ticket_create_and_list")
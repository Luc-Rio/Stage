from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .auth_utils import (
    ROLE_ADMIN,
    ROLE_CLIENT,
    ROLE_TECH,
    authenticate_admin,
    authenticate_technicien,
    get_client_identity,
    get_role,
    get_technicien,
    require_role,
)
from .forms import (
    CarteSIMCreateForm,
    MaterielCreateForm,
    TechnicienCreateForm,
    TicketAssignForm,
    TicketCreateForm,
)
from .models import CarteSIM, Materiel, Technicien, Ticket


# ───────────────────────── AUTH ─────────────────────────

def login_view(request):
    if get_role(request):
        return redirect(_home_for_role(get_role(request)))

    error = None
    if request.method == "POST":
        role = request.POST.get("role")
        login_id = (request.POST.get("login") or "").strip()
        password = request.POST.get("password") or ""

        if role == ROLE_ADMIN:
            if authenticate_admin(login_id, password):
                request.session["role"] = ROLE_ADMIN
                request.session.pop("technicien_id", None)
                request.session.pop("client_nom", None)
                return redirect("admin_dashboard")
            error = "Identifiants admin incorrects."

        elif role == ROLE_TECH:
            tech = authenticate_technicien(login_id, password)
            if tech:
                request.session["role"] = ROLE_TECH
                request.session["technicien_id"] = tech.id
                request.session.pop("client_nom", None)
                return redirect("tech_dashboard")
            error = "Identifiants technicien incorrects."

        elif role == ROLE_CLIENT:
            nom = (request.POST.get("client_nom") or "").strip()
            tel = (request.POST.get("client_telephone") or "").strip()
            if nom:
                request.session["role"] = ROLE_CLIENT
                request.session["client_nom"] = nom
                request.session["client_telephone"] = tel
                request.session.pop("technicien_id", None)
                return redirect("client_dashboard")
            error = "Veuillez indiquer votre nom."
        else:
            error = "Choisissez un espace."

    return render(request, "interventions/login.html", {"error": error})


def logout_view(request):
    request.session.flush()
    return redirect("login")


def _home_for_role(role):
    if role == ROLE_ADMIN:
        return "admin_dashboard"
    if role == ROLE_TECH:
        return "tech_dashboard"
    return "client_dashboard"


# ───────────────────────── CLIENT ─────────────────────────

@require_role(ROLE_CLIENT)
def client_dashboard(request):
    identity = get_client_identity(request)
    form = TicketCreateForm(initial={
        "client_nom": identity.get("nom", ""),
        "telephone_contact": identity.get("telephone", ""),
    })

    if request.method == "POST" and "create_ticket" in request.POST:
        form = TicketCreateForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            if not ticket.client_nom:
                ticket.client_nom = identity["nom"]
            if not ticket.telephone_contact and identity["telephone"]:
                ticket.telephone_contact = identity["telephone"]
            ticket.save()
            return redirect("client_dashboard")

    tickets = Ticket.objects.filter(client_nom__icontains=identity["nom"]).order_by("-date_creation")

    stats = {
        "total": tickets.count(),
        "en_attente": tickets.filter(statut_client=Ticket.StatutClient.EN_ATTENTE).count(),
        "en_cours": tickets.filter(statut_client=Ticket.StatutClient.EN_COURS).count(),
        "valides": tickets.filter(statut_client=Ticket.StatutClient.VALIDE).count(),
    }

    return render(request, "interventions/client_dashboard.html", {
        "form": form,
        "tickets": tickets,
        "stats": stats,
        "identity": identity,
        "role": ROLE_CLIENT,
    })


@require_role(ROLE_CLIENT)
def client_ticket_statut(request, ticket_id, nouveau_statut):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    identity = get_client_identity(request)
    if identity["nom"].lower() not in (ticket.client_nom or "").lower():
        return redirect("client_dashboard")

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
    return redirect("client_dashboard")


# ───────────────────────── ADMIN — pages séparées ─────────────────────────

def _admin_stats():
    tickets = Ticket.objects.all()
    sims = CarteSIM.objects.all()
    materiels = Materiel.objects.all()
    return {
        "tickets": tickets.count(),
        "a_assigner": tickets.filter(statut_technique=Ticket.StatutTechnique.A_ASSIGNER).count(),
        "en_cours": tickets.filter(statut_technique=Ticket.StatutTechnique.EN_COURS).count(),
        "clotures": tickets.filter(statut_technique=Ticket.StatutTechnique.CLOTURE).count(),
        "techniciens": Technicien.objects.count(),
        "sims_dispo": sims.filter(statut=CarteSIM.StatutSIM.DISPONIBLE).count(),
        "materiels_stock": materiels.filter(statut=Materiel.StatutMateriel.EN_STOCK).count(),
        "materiels_ready": materiels.filter(statut=Materiel.StatutMateriel.READY_TO_USE).count(),
    }


@require_role(ROLE_ADMIN)
def admin_dashboard(request):
    return render(request, "interventions/admin/dashboard.html", {
        "stats": _admin_stats(),
        "role": ROLE_ADMIN,
        "admin_section": "dashboard",
    })


@require_role(ROLE_ADMIN)
def admin_techniciens(request):
    if request.method == "POST":
        form = TechnicienCreateForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect("admin_techniciens")
    else:
        form = TechnicienCreateForm()

    return render(request, "interventions/admin/techniciens.html", {
        "tech_form": form,
        "techniciens": Technicien.objects.all(),
        "stats": _admin_stats(),
        "role": ROLE_ADMIN,
        "admin_section": "techniciens",
    })


@require_role(ROLE_ADMIN)
def admin_sims(request):
    if request.method == "POST":
        form = CarteSIMCreateForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("admin_sims")
    else:
        form = CarteSIMCreateForm()

    sims = CarteSIM.objects.all()
    sims_par_statut = []
    for code, label in CarteSIM.StatutSIM.choices:
        items = [s for s in sims if s.statut == code]
        sims_par_statut.append({"code": code, "label": label, "count": len(items), "items": items})

    return render(request, "interventions/admin/sims.html", {
        "sim_form": form,
        "sims": sims,
        "sims_par_statut": sims_par_statut,
        "stats": _admin_stats(),
        "role": ROLE_ADMIN,
        "admin_section": "sims",
    })


@require_role(ROLE_ADMIN)
def admin_stock(request):
    if request.method == "POST" and "create_materiel" in request.POST:
        form = MaterielCreateForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("admin_stock")
    else:
        form = MaterielCreateForm()

    materiels = Materiel.objects.select_related("sim_card", "technicien_assigne").all()
    techniciens = Technicien.objects.all()
    sims = CarteSIM.objects.filter(statut=CarteSIM.StatutSIM.DISPONIBLE)
    types_materiel = (
        Materiel.objects.exclude(type_materiel="")
        .values_list("type_materiel", flat=True)
        .distinct()
        .order_by("type_materiel")
    )

    materiels_par_statut = []
    for code, label in Materiel.StatutMateriel.choices:
        items = [m for m in materiels if m.statut == code]
        materiels_par_statut.append({"code": code, "label": label, "count": len(items), "items": items})

    return render(request, "interventions/admin/stock.html", {
        "materiel_form": form,
        "materiels": materiels,
        "materiels_par_statut": materiels_par_statut,
        "techniciens": techniciens,
        "sims": sims,
        "types_materiel": types_materiel,
        "stats": _admin_stats(),
        "role": ROLE_ADMIN,
        "admin_section": "stock",
    })


@require_role(ROLE_ADMIN)
def admin_tickets(request):
    tickets = Ticket.objects.all().order_by("-date_creation")
    techniciens = Technicien.objects.all()

    tickets_par_statut = []
    for code, label in Ticket.StatutTechnique.choices:
        items = [t for t in tickets if t.statut_technique == code]
        tickets_par_statut.append({"code": code, "label": label, "count": len(items), "items": items})

    return render(request, "interventions/admin/tickets.html", {
        "tickets": tickets,
        "tickets_par_statut": tickets_par_statut,
        "techniciens": techniciens,
        "stats": _admin_stats(),
        "role": ROLE_ADMIN,
        "admin_section": "tickets",
    })


@require_role(ROLE_ADMIN)
def admin_ticket_assigner(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    if request.method == "POST":
        nom_tech = (request.POST.get("technicien_nom") or "").strip()
        if nom_tech:
            ticket.technicien_nom = nom_tech
            if ticket.statut_technique == Ticket.StatutTechnique.A_ASSIGNER:
                ticket.statut_technique = Ticket.StatutTechnique.EN_ATTENTE_ACCEPTATION
            ticket.statut_client = Ticket.StatutClient.EN_COURS
            ticket.save()
    return redirect("admin_tickets")


@require_role(ROLE_ADMIN)
def admin_ticket_cloturer(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    if request.method == "POST":
        ticket.statut_technique = Ticket.StatutTechnique.CLOTURE
        if not ticket.date_cloture:
            ticket.date_cloture = timezone.now()
        ticket.marquer_materiels_installes()
        ticket.save()
    return redirect("admin_tickets")


@require_role(ROLE_ADMIN)
def admin_materiel_attribuer_sim(request, materiel_id):
    materiel = get_object_or_404(Materiel, id=materiel_id)
    if request.method == "POST":
        sim_id = request.POST.get("sim_id")
        if sim_id:
            sim = get_object_or_404(CarteSIM, id=sim_id)
            try:
                materiel.attribuer_sim(sim)
            except ValidationError:
                pass
    return redirect("admin_stock")


@require_role(ROLE_ADMIN)
def admin_materiel_assigner_tech(request, materiel_id):
    materiel = get_object_or_404(Materiel, id=materiel_id)
    if request.method == "POST":
        technicien_id = request.POST.get("technicien_id")
        if technicien_id:
            technicien = get_object_or_404(Technicien, id=technicien_id)
            try:
                materiel.assigner_technicien(technicien)
            except ValidationError:
                pass
    return redirect("admin_stock")


@require_role(ROLE_ADMIN)
def admin_materiel_annuler(request, materiel_id):
    materiel = get_object_or_404(Materiel, id=materiel_id)
    if request.method == "POST":
        try:
            materiel.annuler_assignation()
        except ValidationError:
            pass
    return redirect("admin_stock")


# ───────────────────────── TECHNICIEN ─────────────────────────

@require_role(ROLE_TECH)
def tech_dashboard(request):
    tech = get_technicien(request)
    if not tech:
        request.session.flush()
        return redirect("login")

    tech_label = f"{tech.identification} - {tech.nom} {tech.prenom}"
    all_assigned = Ticket.objects.exclude(technicien_nom="").exclude(
        statut_technique=Ticket.StatutTechnique.CLOTURE
    )
    tickets_assignes = [
        t for t in all_assigned
        if tech.identification in (t.technicien_nom or "") or tech_label in (t.technicien_nom or "")
    ]

    materiels_assignes = Materiel.objects.select_related("sim_card", "technicien_assigne").filter(
        technicien_assigne=tech,
        statut__in=[
            Materiel.StatutMateriel.ASSIGNE,
            Materiel.StatutMateriel.CONTRE_ASSIGNE,
        ],
    )
    materiels_contre = Materiel.objects.select_related("sim_card", "technicien_assigne").filter(
        technicien_assigne=tech,
        statut=Materiel.StatutMateriel.CONTRE_ASSIGNE,
    )

    tickets_par_statut = []
    for code, label in Ticket.StatutTechnique.choices:
        if code == Ticket.StatutTechnique.CLOTURE:
            continue
        items = [t for t in tickets_assignes if t.statut_technique == code]
        tickets_par_statut.append({"code": code, "label": label, "count": len(items), "items": items})

    stats = {
        "tickets": len(tickets_assignes),
        "en_cours": sum(1 for t in tickets_assignes if t.statut_technique == Ticket.StatutTechnique.EN_COURS),
        "attente_accept": sum(
            1 for t in tickets_assignes
            if t.statut_technique == Ticket.StatutTechnique.EN_ATTENTE_ACCEPTATION
        ),
        "materiels": materiels_assignes.count(),
    }

    return render(request, "interventions/tech_dashboard.html", {
        "tech": tech,
        "tickets_assignes": tickets_assignes,
        "tickets_par_statut": tickets_par_statut,
        "materiels_assignes": materiels_assignes,
        "materiels_contre_assignes": materiels_contre,
        "stats": stats,
        "role": ROLE_TECH,
    })


@require_role(ROLE_TECH)
def tech_ticket_statut(request, ticket_id, nouvel_etat):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    tech = get_technicien(request)
    if not tech or tech.identification not in (ticket.technicien_nom or ""):
        return redirect("tech_dashboard")

    etats_autorises = {
        Ticket.StatutTechnique.EN_COURS,
        Ticket.StatutTechnique.CONTRE_ASSIGNE,
        Ticket.StatutTechnique.EN_ATTENTE_CLOTURE,
        Ticket.StatutTechnique.CLOTURE,
    }

    if request.method == "POST" and nouvel_etat in etats_autorises:
        est_installation = "INSTALL" in str(getattr(ticket, "type_intervention", "")).upper()

        if nouvel_etat == Ticket.StatutTechnique.CONTRE_ASSIGNE and est_installation:
            materiels_ids = request.POST.getlist("materiels_installation")
            if not materiels_ids:
                return redirect("tech_dashboard")
            materiels_valides = Materiel.objects.filter(
                id__in=materiels_ids,
                statut=Materiel.StatutMateriel.CONTRE_ASSIGNE,
            )
            if not materiels_valides.exists():
                return redirect("tech_dashboard")
            ticket.materiels_installation.set(materiels_valides)

        # Photo obligatoire pour demander la clôture (installation terminée)
        if nouvel_etat == Ticket.StatutTechnique.EN_ATTENTE_CLOTURE:
            photo = request.FILES.get("photo_installation")
            if photo:
                ticket.photo_installation = photo
            # on accepte même sans photo pour rester souple, mais le champ est proposé

        ticket.statut_technique = nouvel_etat
        if nouvel_etat == Ticket.StatutTechnique.EN_COURS and not ticket.date_acceptation:
            ticket.date_acceptation = timezone.now()
        elif nouvel_etat == Ticket.StatutTechnique.CLOTURE:
            ticket.date_cloture = timezone.now()
            ticket.marquer_materiels_installes()
        ticket.save()

    return redirect("tech_dashboard")


@require_role(ROLE_TECH)
def tech_materiel_contre_assigner(request, materiel_id):
    materiel = get_object_or_404(Materiel, id=materiel_id)
    tech = get_technicien(request)
    if not tech or materiel.technicien_assigne_id != tech.id:
        return redirect("tech_dashboard")
    if request.method == "POST":
        try:
            materiel.confirmer_reception()
        except ValidationError:
            pass
    return redirect("tech_dashboard")


@require_role(ROLE_TECH)
def tech_materiel_annuler(request, materiel_id):
    materiel = get_object_or_404(Materiel, id=materiel_id)
    tech = get_technicien(request)
    if not tech or materiel.technicien_assigne_id != tech.id:
        return redirect("tech_dashboard")
    if request.method == "POST":
        try:
            materiel.annuler_assignation()
        except ValidationError:
            pass
    return redirect("tech_dashboard")

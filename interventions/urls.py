from django.urls import path
from . import views

urlpatterns = [
    path("", views.ticket_create_and_list, name="ticket_create_and_list"),
    path(
        "<int:ticket_id>/statut/<str:nouveau_statut>/",
        views.ticket_update_statut,
        name="ticket_update_statut",
    ),
    path(
        "<int:ticket_id>/assigner/",
        views.ticket_assigner_technicien,
        name="ticket_assigner_technicien",
    ),
    path(
        "<int:ticket_id>/technicien/<str:nouvel_etat>/",
        views.ticket_technicien_statut,
        name="ticket_technicien_statut",
    ),
    path(
        "techniciens/nouveau/",
        views.technicien_create,
        name="technicien_create",
    ),
    path(
        "stock/sim/nouvelle/",
        views.sim_create,
        name="sim_create",
    ),
    path(
        "stock/materiel/nouveau/",
        views.materiel_create,
        name="materiel_create",
    ),
    path(
        "stock/materiel/<int:materiel_id>/attribuer-sim/",
        views.materiel_attribuer_sim,
        name="materiel_attribuer_sim",
    ),
    path(
        "stock/materiel/<int:materiel_id>/assigner-technicien/",
        views.materiel_assigner_technicien,
        name="materiel_assigner_technicien",
    ),
    path(
        "stock/materiel/<int:materiel_id>/contre-assigner/",
        views.materiel_contre_assigner,
        name="materiel_contre_assigner",
    ),
    path(
        "stock/materiel/<int:materiel_id>/annuler-assignation/",
        views.materiel_annuler_assignation,
        name="materiel_annuler_assignation",
    ),
]
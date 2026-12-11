from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    # Client
    path("client/", views.client_dashboard, name="client_dashboard"),
    path(
        "client/ticket/<int:ticket_id>/statut/<str:nouveau_statut>/",
        views.client_ticket_statut,
        name="client_ticket_statut",
    ),

    # Admin — pages séparées
    path("admin-space/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-space/techniciens/", views.admin_techniciens, name="admin_techniciens"),
    path("admin-space/sims/", views.admin_sims, name="admin_sims"),
    path("admin-space/stock/", views.admin_stock, name="admin_stock"),
    path("admin-space/tickets/", views.admin_tickets, name="admin_tickets"),
    path(
        "admin-space/ticket/<int:ticket_id>/assigner/",
        views.admin_ticket_assigner,
        name="admin_ticket_assigner",
    ),
    path(
        "admin-space/ticket/<int:ticket_id>/cloturer/",
        views.admin_ticket_cloturer,
        name="admin_ticket_cloturer",
    ),
    path(
        "admin-space/materiel/<int:materiel_id>/sim/",
        views.admin_materiel_attribuer_sim,
        name="admin_materiel_attribuer_sim",
    ),
    path(
        "admin-space/materiel/<int:materiel_id>/assigner/",
        views.admin_materiel_assigner_tech,
        name="admin_materiel_assigner_tech",
    ),
    path(
        "admin-space/materiel/<int:materiel_id>/annuler/",
        views.admin_materiel_annuler,
        name="admin_materiel_annuler",
    ),

    # Technicien
    path("tech/", views.tech_dashboard, name="tech_dashboard"),
    path(
        "tech/ticket/<int:ticket_id>/<str:nouvel_etat>/",
        views.tech_ticket_statut,
        name="tech_ticket_statut",
    ),
    path(
        "tech/materiel/<int:materiel_id>/reception/",
        views.tech_materiel_contre_assigner,
        name="tech_materiel_contre_assigner",
    ),
    path(
        "tech/materiel/<int:materiel_id>/annuler/",
        views.tech_materiel_annuler,
        name="tech_materiel_annuler",
    ),
]

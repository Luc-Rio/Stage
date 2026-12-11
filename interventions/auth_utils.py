from functools import wraps
from django.shortcuts import redirect
from django.contrib.auth.hashers import check_password
from .models import Technicien


ROLE_ADMIN = "admin"
ROLE_TECH = "technicien"
ROLE_CLIENT = "client"

# Compte admin par défaut (changeable en prod)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


def get_role(request):
    return request.session.get("role")


def get_technicien(request):
    tech_id = request.session.get("technicien_id")
    if not tech_id:
        return None
    try:
        return Technicien.objects.get(pk=tech_id)
    except Technicien.DoesNotExist:
        return None


def get_client_identity(request):
    return {
        "nom": request.session.get("client_nom", ""),
        "telephone": request.session.get("client_telephone", ""),
    }


def require_role(*roles):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            role = get_role(request)
            if role not in roles:
                return redirect("login")
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


def authenticate_admin(username, password):
    return username == ADMIN_USERNAME and password == ADMIN_PASSWORD


def authenticate_technicien(login, password):
    """login = identification ou mail"""
    tech = (
        Technicien.objects.filter(identification=login).first()
        or Technicien.objects.filter(mail=login).first()
    )
    if tech and check_password(password, tech.password):
        return tech
    return None

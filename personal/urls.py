from django.urls import path
from . import views

app_name = "personal"

urlpatterns = [
    path("", views.personal_listar, name="personal_listar"),
    path("crear/", views.personal_crear, name="personal_crear"),
    path("<int:pk>/editar/", views.personal_editar, name="personal_editar"),
    path("<int:pk>/roles/", views.personal_asignar_roles, name="personal_asignar_roles"),
    path("<int:pk>/permisos/", views.personal_asignar_permisos, name="personal_asignar_permisos"),
    path("<int:pk>/desactivar/", views.personal_desactivar, name="personal_desactivar"),
    path("sincronizar-permisos/", views.personal_sincronizar_permisos, name="personal_sincronizar_permisos"),

    path("mi-perfil/", views.personal_mi_perfil, name="personal_mi_perfil"),
    path("auditoria/", views.personal_auditoria, name="personal_auditoria"),

    path("grupos/", views.grupo_listar, name="grupo_listar"),
    path("grupos/crear/", views.grupo_crear, name="grupo_crear"),
    path("grupos/<int:pk>/editar/", views.grupo_editar, name="grupo_editar"),
]

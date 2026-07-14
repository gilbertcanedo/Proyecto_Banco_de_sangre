from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User, Group
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse, NoReverseMatch
from django.views.decorators.http import require_POST

from panel.utils.permisos import requiere_permiso, invalidar_cache_permisos_usuario

from .models import PersonalResponsable, PermisoMenu, PermisoUsuario
from .forms import (
    PersonalResponsableForm,
    UsuarioCreacionForm,
    AsignarRolForm,
    GrupoForm,
)
from .services.personal_service import crear_usuario_para_personal


# ══════════════════════════════════════════════════════════════════════════
# Personal Responsable -- superusuario o grupo Banco_de_Sangre
# ══════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('personal:personal_listar')
def personal_listar(request):
    personal = PersonalResponsable.objects.select_related(
        "usuario_fk", "tipo_documento_fk"
    ).order_by("nombre")

    return render(request, "personal/personal_list.html", {
        "personal": personal,
    })


@login_required
@requiere_permiso('personal:personal_listar')
def personal_crear(request):
    password_generada = None
    usuario_creado = None

    if request.method == "POST":
        form = PersonalResponsableForm(request.POST, request.FILES)
        crear_usuario = request.POST.get("crear_usuario") == "on"
        form_usuario = UsuarioCreacionForm(request.POST) if crear_usuario else None

        formularios_validos = form.is_valid() and (not crear_usuario or form_usuario.is_valid())

        if formularios_validos:
            personal = form.save(commit=False)

            if crear_usuario:
                usuario_creado, password_generada = crear_usuario_para_personal(
                    username=form_usuario.cleaned_data["username"],
                    email=form_usuario.cleaned_data["email"],
                    first_name=form_usuario.cleaned_data["first_name"],
                    last_name=form_usuario.cleaned_data["last_name"],
                )
                personal.usuario_fk = usuario_creado

            personal.save()

            if password_generada:
                return render(request, "personal/personal_password_generada.html", {
                    "usuario": usuario_creado,
                    "password": password_generada,
                    "personal": personal,
                })

            messages.success(request, "Personal Responsable creado correctamente.")
            return redirect("personal:personal_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = PersonalResponsableForm()
        form_usuario = UsuarioCreacionForm()

    return render(request, "personal/personal_form.html", {
        "form": form,
        "form_usuario": form_usuario,
        "titulo": "Registrar Personal Responsable",
        "boton": "Guardar",
        "modo_edicion": False,
    })


@login_required
@requiere_permiso('personal:personal_listar')
def personal_editar(request, pk):
    personal = get_object_or_404(
        PersonalResponsable.objects.select_related("usuario_fk"), pk=pk
    )

    if request.method == "POST":
        form = PersonalResponsableForm(request.POST, request.FILES, instance=personal)

        if form.is_valid():
            form.save()
            messages.success(request, "Personal Responsable actualizado correctamente.")
            return redirect("personal:personal_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = PersonalResponsableForm(instance=personal)

    return render(request, "personal/personal_form.html", {
        "form": form,
        "form_usuario": None,
        "titulo": "Editar Personal Responsable",
        "boton": "Guardar Cambios",
        "modo_edicion": True,
        "personal": personal,
    })


@login_required
@requiere_permiso('personal:personal_listar')
def personal_asignar_roles(request, pk):
    personal = get_object_or_404(PersonalResponsable.objects.select_related("usuario_fk"), pk=pk)

    if not personal.usuario_fk:
        messages.error(
            request,
            "Este Personal Responsable no tiene un usuario del sistema asociado. "
            "Edítelo primero para vincularle un usuario."
        )
        return redirect("personal:personal_listar")

    usuario = personal.usuario_fk

    if request.method == "POST":
        form = AsignarRolForm(request.POST)
        if form.is_valid():
            usuario.groups.set(form.cleaned_data["grupos"])
            messages.success(request, f"Roles de '{usuario.username}' actualizados correctamente.")
            return redirect("personal:personal_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = AsignarRolForm(initial={"grupos": usuario.groups.all()})

    return render(request, "personal/personal_asignar_roles.html", {
        "form": form,
        "personal": personal,
        "usuario": usuario,
    })


@login_required
@requiere_permiso('personal:personal_listar')
def personal_asignar_permisos(request, pk):
    personal = get_object_or_404(PersonalResponsable.objects.select_related("usuario_fk"), pk=pk)

    if not personal.usuario_fk:
        messages.error(
            request,
            "Este Personal Responsable no tiene un usuario del sistema asociado. "
            "Edítelo primero para vincularle un usuario."
        )
        return redirect("personal:personal_listar")

    usuario = personal.usuario_fk

    # Cargar catálogo agrupado por sección
    todos = PermisoMenu.objects.filter(activo=True).order_by('seccion', 'orden')
    secciones = {}
    for p in todos:
        secciones.setdefault(p.seccion, []).append(p)

    permisos_ids = set(
        PermisoUsuario.objects.filter(usuario_fk=usuario).values_list('permiso_fk_id', flat=True)
    )

    if request.method == "POST":
        ids_raw = request.POST.getlist('permisos')
        ids_sel = {int(x) for x in ids_raw if x.isdigit()}

        # Reemplazar permisos del usuario
        PermisoUsuario.objects.filter(usuario_fk=usuario).delete()
        permisos_validos = PermisoMenu.objects.filter(pk__in=ids_sel, activo=True)
        PermisoUsuario.objects.bulk_create([
            PermisoUsuario(usuario_fk=usuario, permiso_fk=p)
            for p in permisos_validos
        ])
        invalidar_cache_permisos_usuario(usuario.pk)

        messages.success(
            request,
            f"Permisos de '{usuario.username}' actualizados "
            f"({permisos_validos.count()} permisos asignados)."
        )
        return redirect("personal:personal_listar")

    return render(request, "personal/personal_asignar_permisos.html", {
        "personal": personal,
        "usuario": usuario,
        "secciones": secciones.items(),
        "permisos_ids": permisos_ids,
        "total_asignados": len(permisos_ids),
        "total_disponibles": todos.count(),
    })


@login_required
@require_POST
def personal_sincronizar_permisos(request):
    if not request.user.is_superuser:
        return JsonResponse({'error': 'Solo el superusuario puede sincronizar el catálogo.'}, status=403)

    from personal.management.commands.cargar_permisos_menu import PERMISOS

    creados = 0
    actualizados = 0
    for codigo, nombre_display, seccion, icono, orden in PERMISOS:
        try:
            reverse(codigo)
            activo = True
        except NoReverseMatch:
            activo = False

        permiso, created = PermisoMenu.objects.get_or_create(
            codigo=codigo,
            defaults={
                'nombre_display': nombre_display,
                'seccion': seccion,
                'icono': icono,
                'orden': orden,
                'activo': activo,
            }
        )
        if created:
            creados += 1
        else:
            changed = False
            for campo, valor in [
                ('nombre_display', nombre_display),
                ('seccion', seccion),
                ('icono', icono),
                ('orden', orden),
            ]:
                if getattr(permiso, campo) != valor:
                    setattr(permiso, campo, valor)
                    changed = True
            if changed:
                permiso.save(update_fields=['nombre_display', 'seccion', 'icono', 'orden'])
                actualizados += 1

    return JsonResponse({
        'creados': creados,
        'actualizados': actualizados,
        'total': len(PERMISOS),
    })


@login_required
@requiere_permiso('personal:personal_listar')
def personal_desactivar(request, pk):
    personal = get_object_or_404(PersonalResponsable, pk=pk)

    if request.method == "POST":
        PersonalResponsable.objects.filter(pk=personal.pk).update(activo=False)
        if personal.usuario_fk_id:
            User.objects.filter(pk=personal.usuario_fk_id).update(is_active=False)
        messages.success(request, f"'{personal}' fue desactivado correctamente.")

    return redirect("personal:personal_listar")


@login_required
def personal_mi_perfil(request):
    personal = getattr(request.user, "personal_responsable", None)
    return render(request, "personal/personal_mi_perfil.html", {
        "personal": personal,
    })


# ══════════════════════════════════════════════════════════════════════════
# Gestión de Roles (Groups) -- solo superusuario
# ══════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('personal:grupo_listar')
def grupo_listar(request):
    grupos = Group.objects.all().order_by("name").prefetch_related("user_set")
    filas = [
        {"grupo": g, "total_usuarios": g.user_set.count()}
        for g in grupos
    ]
    return render(request, "personal/grupo_list.html", {"filas": filas})


@login_required
@requiere_permiso('personal:grupo_listar')
def grupo_crear(request):
    if request.method == "POST":
        form = GrupoForm(request.POST)
        if form.is_valid():
            Group.objects.create(name=form.cleaned_data["nombre"])
            messages.success(request, "Rol creado correctamente.")
            return redirect("personal:grupo_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = GrupoForm()

    return render(request, "personal/grupo_form.html", {
        "form": form,
        "titulo": "Crear Rol",
        "boton": "Guardar",
    })


@login_required
@requiere_permiso('personal:grupo_listar')
def grupo_editar(request, pk):
    grupo = get_object_or_404(Group, pk=pk)

    if request.method == "POST":
        form = GrupoForm(request.POST, grupo_actual=grupo)
        if form.is_valid():
            grupo.name = form.cleaned_data["nombre"]
            grupo.save(update_fields=["name"])
            messages.success(request, "Rol actualizado correctamente.")
            return redirect("personal:grupo_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = GrupoForm(initial={"nombre": grupo.name}, grupo_actual=grupo)

    return render(request, "personal/grupo_form.html", {
        "form": form,
        "titulo": "Editar Rol",
        "boton": "Guardar Cambios",
        "grupo": grupo,
    })


# ══════════════════════════════════════════════════════════════════════════
# Auditoría -- solo superusuario
# ══════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('personal:personal_auditoria')
def personal_auditoria(request):
    from inventario.models import InventarioUnidad, Almacenamiento
    from distribucion.models import Distribucion, DistribucionDetalle, DistribucionUnidadesEscaneadas
    from despachos_pacientes.models import EntregaPaciente, EntregaPacienteUnidades
    from rechazos.models import BajaHemocomponente

    modelos_auditados = [
        InventarioUnidad, Almacenamiento,
        Distribucion, DistribucionDetalle, DistribucionUnidadesEscaneadas,
        EntregaPaciente, EntregaPacienteUnidades,
        BajaHemocomponente,
        PersonalResponsable,
    ]

    eventos = []
    for modelo in modelos_auditados:
        historicos = modelo.history.select_related("history_user").order_by("-history_date")[:200]
        for h in historicos:
            eventos.append({
                "fecha": h.history_date,
                "usuario": h.history_user,
                "modelo": modelo.__name__,
                "accion": h.get_history_type_display(),
                "registro_id": h.pk,
            })

    eventos.sort(key=lambda e: e["fecha"], reverse=True)
    eventos = eventos[:200]

    return render(request, "personal/personal_auditoria.html", {
        "eventos": eventos,
    })

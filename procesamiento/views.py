import json
from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from panel.utils.permisos import requiere_permiso
from django.core.exceptions import ValidationError, FieldError
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse

from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.graphics.barcode import code128

from centros.models import EquipoAlmacenamiento
from inventario.models import TipoPosicion, Almacenamiento
from inventario.services.almacenamiento_service import (
    crear_almacenamiento,
    liberar_almacenamiento,
    validar_posicion_libre,
    validar_unidad_sin_almacenamiento_activo,
)
from personal.models import PersonalResponsable
from procesamiento.models import ProcesoPediatrico, InventarioPediatrico, InventarioLavado, InventarioStr
from procesamiento.services.procesamiento_service import (
    registrar_proceso_pediatrico,
    actualizar_inventario_pediatrico,
    eliminar_inventario_pediatrico,
    registrar_inventario_lavado,
    actualizar_inventario_lavado,
    eliminar_inventario_lavado,
    registrar_inventario_str,
    actualizar_inventario_str,
    eliminar_inventario_str,
)
from produccion.models import BolsaHija, CodigoBarraPadre
from productos.models import VarianteHemocomponente, Volumen
from configuracion.services.etiqueta_service import (
    obtener_datos_desde_inventario_pediatrico,
    obtener_datos_desde_inventario_lavado,
    obtener_datos_desde_inventario_str,
    generar_pdf_etiqueta_hemocomponente
)
from procesos.services.flujo_donacion import (
    guardar_almacenamiento,
    guardar_fraccionamiento_pediatrico,
    guardar_fraccionamiento_lavado,
    guardar_fraccionamiento_str,
)








def obtener_personal_responsable_usuario(user):
    campos_posibles = ["usuario_fk", "usuario", "user"]

    for campo in campos_posibles:
        try:
            responsable = PersonalResponsable.objects.filter(**{campo: user}).first()
            if responsable:
                return responsable
        except FieldError:
            continue

    return PersonalResponsable.objects.first()


def buscar_bolsa_hija_habilitada(codigo):
    bolsa = BolsaHija.objects.filter(
        codigo_hijo=codigo,
        resultado="CONCLUIDO",
        descarte=False
    ).first()

    if bolsa:
        return bolsa, None

    codigo_padre = CodigoBarraPadre.objects.filter(
        codigo=codigo
    ).first()

    if codigo_padre:
        bolsas = BolsaHija.objects.filter(
            codigo_barra_padre_fk=codigo_padre,
            resultado="CONCLUIDO",
            descarte=False
        )

        total = bolsas.count()

        if total == 1:
            return bolsas.first(), None

        if total > 1:
            return None, "El código padre tiene varias bolsas hijas habilitadas. Seleccione una bolsa hija del listado."

    return None, "No se encontró una bolsa hija habilitada con ese código."


@login_required
@requiere_permiso('procesamiento:pediatrico_panel')
def pediatrico_panel(request):
    bolsas_habilitadas = BolsaHija.objects.select_related(
        "codigo_barra_padre_fk",
        "codigo_barra_padre_fk__donacion_fk",
        "codigo_barra_padre_fk__donacion_fk__donante_fk",
        "id_grupo_sanguineo",
        "tipo_hemocomponente_fk",
        "volumen_fk",
    ).filter(
        resultado="CONCLUIDO",
        descarte=False
    ).order_by("-id")[:100]

    return render(
        request,
        "procesamiento/pediatrico_panel.html",
        {
            "bolsas_habilitadas": bolsas_habilitadas,
        }
    )


@login_required
def pediatrico_buscar_codigo(request):
    codigo = request.GET.get("codigo", "").strip()

    if not codigo:
        return JsonResponse({
            "ok": False,
            "error": "Debe ingresar un código de barras."
        }, status=400)

    bolsa, error = buscar_bolsa_hija_habilitada(codigo)

    if error:
        return JsonResponse({
            "ok": False,
            "error": error
        }, status=404)

    return JsonResponse({
        "ok": True,
        "redirect_url": f"/procesamiento/pediatrico/{bolsa.id}/registro/"
    })


@login_required
@requiere_permiso('procesamiento:pediatrico_panel')
def pediatrico_registro(request, bolsa_id):
    bolsa = get_object_or_404(
        BolsaHija.objects.select_related(
            "codigo_barra_padre_fk",
            "codigo_barra_padre_fk__donacion_fk",
            "codigo_barra_padre_fk__donacion_fk__donante_fk",
            "id_grupo_sanguineo",
            "tipo_hemocomponente_fk",
            "volumen_fk",
        ),
        id=bolsa_id
    )

    donacion = bolsa.codigo_barra_padre_fk.donacion_fk
    extraccion = donacion.extraccion_set.first()

    variantes = VarianteHemocomponente.objects.select_related(
        "tipo_hemocomponente_fk"
    ).order_by(
        "tipo_hemocomponente_fk__codigo",
        "sufijo"
    )

    equipos = EquipoAlmacenamiento.objects.all().order_by("descripcion")

    if request.method == "POST":
        try:
            fracciones_json = request.POST.get("fracciones_json", "[]")
            fracciones = json.loads(fracciones_json)

            usuario_responsable = obtener_personal_responsable_usuario(request.user)

            if not usuario_responsable:
                raise ValidationError(
                    "No existe PersonalResponsable registrado para asociar el proceso."
                )

            proceso, inventarios = registrar_proceso_pediatrico(
                bolsa=bolsa,
                usuario_responsable=usuario_responsable,
                fracciones=fracciones
            )

            guardar_fraccionamiento_pediatrico(donacion)
            messages.success(
                request,
                f"Proceso pediátrico registrado correctamente. Fracciones creadas: {len(inventarios)}."
            )

            return redirect('procesos:donacion_dashboard', donacion_id=donacion.id)

        except ValidationError as e:
            messages.error(
                request,
                e.messages[0] if hasattr(e, "messages") else str(e)
            )

        except Exception as e:
            messages.error(
                request,
                f"No se pudo registrar el proceso pediátrico: {str(e)}"
            )

    return render(
        request,
        "procesamiento/pediatrico_form.html",
        {
            "bolsa": bolsa,
            "donacion": donacion,
            "extraccion": extraccion,
            "variantes": variantes,
            "equipos": equipos,
        }
    )


@login_required
def posiciones_libres_pediatrico(request):
    equipo_id = request.GET.get("equipo_id")

    posiciones = TipoPosicion.objects.filter(
        equipo_almacenamiento_fk_id=equipo_id,
        ocupada=False
    ).order_by("fila", "columna")

    data = []

    for p in posiciones:
        data.append({
            "id": p.id,
            "texto": f"Fila {p.fila} - Columna {p.columna}"
        })

    return JsonResponse({
        "ok": True,
        "posiciones": data
    })


@login_required
@requiere_permiso('procesamiento:pediatrico_listar')
def pediatrico_listar(request):
    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    procesos = ProcesoPediatrico.objects.select_related(
        "bolsa_madre_origen",
        "bolsa_madre_origen__tipo_hemocomponente_fk",
        "bolsa_madre_origen__id_grupo_sanguineo",
        "usuario_responsable",
    ).prefetch_related(
        "inventariopediatrico_set",
        "inventariopediatrico_set__variante_hemocomponente",
        "inventariopediatrico_set__tipo_hemocomponente",
        "inventariopediatrico_set__id_grupo_sanguineo",
        "inventariopediatrico_set__volumen",
    ).order_by("-id")

    if fecha_inicio:
        procesos = procesos.filter(fecha_proceso__date__gte=fecha_inicio)

    if fecha_fin:
        procesos = procesos.filter(fecha_proceso__date__lte=fecha_fin)

    variantes = VarianteHemocomponente.objects.select_related(
        "tipo_hemocomponente_fk"
    ).order_by(
        "tipo_hemocomponente_fk__codigo",
        "sufijo"
    )

    return render(
        request,
        "procesamiento/pediatrico_list.html",
        {
            "procesos": procesos,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
            "variantes": variantes,
        }
    )


@login_required
@requiere_permiso('procesamiento:pediatrico_panel')
def pediatrico_eliminar(request, proceso_id):
    proceso = get_object_or_404(ProcesoPediatrico, id=proceso_id)

    if request.method == "POST":
        try:
            inventarios = InventarioPediatrico.objects.filter(
                proceso_pediatrico=proceso
            )

            for inventario in inventarios:
                eliminar_inventario_pediatrico(inventario)

            proceso.delete()

            messages.success(
                request,
                "Proceso pediátrico eliminado correctamente."
            )

        except Exception as e:
            messages.error(
                request,
                f"No se pudo eliminar el proceso pediátrico: {str(e)}"
            )

    return redirect("procesamiento:pediatrico_listar")


@login_required
@requiere_permiso('procesamiento:pediatrico_panel')
def pediatrico_inventario_editar(request, inventario_id):
    inventario = get_object_or_404(InventarioPediatrico, id=inventario_id)

    if request.method == "POST":
        try:
            actualizar_inventario_pediatrico(
                inventario=inventario,
                variante_id=request.POST.get("variante_id"),
                cantidad=request.POST.get("cantidad"),
                fecha_fraccionamiento=request.POST.get("fecha_fraccionamiento"),
                hora_fraccionamiento=request.POST.get("hora_fraccionamiento"),
                fecha_vencimiento=request.POST.get("fecha_vencimiento"),
                hora_vencimiento=request.POST.get("hora_vencimiento"),
            )

            messages.success(
                request,
                "Fracción pediátrica actualizada correctamente."
            )

        except Exception as e:
            messages.error(
                request,
                f"No se pudo actualizar la fracción pediátrica: {str(e)}"
            )

    return redirect("procesamiento:pediatrico_listar")


@login_required
@requiere_permiso('procesamiento:pediatrico_panel')
def pediatrico_inventario_eliminar(request, inventario_id):
    inventario = get_object_or_404(InventarioPediatrico, id=inventario_id)

    if request.method == "POST":
        try:
            eliminar_inventario_pediatrico(inventario)

            messages.success(
                request,
                "Fracción pediátrica eliminada correctamente."
            )

        except Exception as e:
            messages.error(
                request,
                f"No se pudo eliminar la fracción pediátrica: {str(e)}"
            )

    return redirect("procesamiento:pediatrico_listar")


@login_required
@requiere_permiso('procesamiento:pediatrico_listar')
def pediatrico_etiqueta_pdf(request, inventario_id):
    inventario = get_object_or_404(
        InventarioPediatrico.objects.select_related(
            "proceso_pediatrico",
            "proceso_pediatrico__bolsa_madre_origen",
            "proceso_pediatrico__bolsa_madre_origen__codigo_barra_padre_fk",
            "proceso_pediatrico__bolsa_madre_origen__codigo_barra_padre_fk__donacion_fk",
            "tipo_hemocomponente",
            "id_grupo_sanguineo",
            "volumen",
            "variante_hemocomponente",
        ),
        id=inventario_id
    )

    datos = obtener_datos_desde_inventario_pediatrico(inventario)

    return generar_pdf_etiqueta_hemocomponente(datos)

    

@login_required
@requiere_permiso('procesamiento:pediatrico_listar')
def pediatrico_codigo_barra_imprimir(request, inventario_id):
    inventario = get_object_or_404(
        InventarioPediatrico.objects.select_related(
            "tipo_hemocomponente",
            "id_grupo_sanguineo",
            "volumen",
        ),
        id=inventario_id
    )

    return render(
        request,
        "procesamiento/pediatrico_codigo_barra.html",
        {
            "inventario": inventario
        }
    )


@login_required
@requiere_permiso('procesamiento:pediatrico_listar')
def pediatrico_etiquetas_multiples(request, proceso_id):
    proceso = get_object_or_404(
        ProcesoPediatrico.objects.select_related(
            "bolsa_madre_origen",
            "bolsa_madre_origen__tipo_hemocomponente_fk",
            "bolsa_madre_origen__id_grupo_sanguineo",
            "usuario_responsable",
        ),
        id=proceso_id
    )

    inventarios = InventarioPediatrico.objects.select_related(
        "tipo_hemocomponente",
        "id_grupo_sanguineo",
        "volumen",
        "variante_hemocomponente",
    ).filter(
        proceso_pediatrico=proceso
    ).order_by("id")

    if not inventarios.exists():
        messages.error(
            request,
            "Este proceso pediátrico no tiene fracciones registradas para imprimir."
        )
        return redirect("procesamiento:pediatrico_listar")

    return render(
        request,
        "procesamiento/pediatrico_etiquetas_multiples.html",
        {
            "proceso": proceso,
            "inventarios": inventarios,
        }
    )


# ══════════════════════════════════════════════════════════════════
#  LAVADO
# ══════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('procesamiento:lavado_panel')
def lavado_panel(request):
    bolsas_habilitadas = BolsaHija.objects.select_related(
        "codigo_barra_padre_fk",
        "codigo_barra_padre_fk__donacion_fk",
        "codigo_barra_padre_fk__donacion_fk__donante_fk",
        "id_grupo_sanguineo",
        "tipo_hemocomponente_fk",
        "volumen_fk",
    ).filter(
        resultado="CONCLUIDO",
        descarte=False
    ).order_by("-id")[:100]

    return render(
        request,
        "procesamiento/lavado_panel.html",
        {
            "bolsas_habilitadas": bolsas_habilitadas,
        }
    )


@login_required
def lavado_buscar_codigo(request):
    codigo = request.GET.get("codigo", "").strip()

    if not codigo:
        return JsonResponse({
            "ok": False,
            "error": "Debe ingresar un código de barras."
        }, status=400)

    bolsa, error = buscar_bolsa_hija_habilitada(codigo)

    if error:
        return JsonResponse({
            "ok": False,
            "error": error
        }, status=404)

    return JsonResponse({
        "ok": True,
        "redirect_url": f"/procesamiento/lavado/{bolsa.id}/registro/"
    })


@login_required
@requiere_permiso('procesamiento:lavado_panel')
def lavado_registro(request, bolsa_id):
    bolsa = get_object_or_404(
        BolsaHija.objects.select_related(
            "codigo_barra_padre_fk",
            "codigo_barra_padre_fk__donacion_fk",
            "codigo_barra_padre_fk__donacion_fk__donante_fk",
            "id_grupo_sanguineo",
            "tipo_hemocomponente_fk",
            "volumen_fk",
        ),
        id=bolsa_id
    )

    donacion = bolsa.codigo_barra_padre_fk.donacion_fk
    extraccion = donacion.extraccion_set.first()

    variantes = VarianteHemocomponente.objects.select_related(
        "tipo_hemocomponente_fk"
    ).order_by(
        "tipo_hemocomponente_fk__codigo",
        "sufijo"
    )

    equipos = EquipoAlmacenamiento.objects.all().order_by("descripcion")

    if request.method == "POST":
        try:
            variante_id = request.POST.get("variante_id")
            cantidad = request.POST.get("cantidad")
            lote = request.POST.get("lote", "").strip()
            tubuladura = request.POST.get("tubuladura", "").strip()
            fecha_lavado = request.POST.get("fecha_lavado")
            fecha_vencimiento = request.POST.get("fecha_vencimiento")
            hora_vencimiento = request.POST.get("hora_vencimiento") or None
            posicion_id = request.POST.get("posicion_id") or None

            if not variante_id:
                raise ValidationError("Debe seleccionar una variante.")

            variante = VarianteHemocomponente.objects.select_related(
                "tipo_hemocomponente_fk"
            ).get(id=variante_id)

            inventario = registrar_inventario_lavado(
                bolsa=bolsa,
                variante=variante,
                cantidad=cantidad,
                lote=lote,
                tubuladura=tubuladura,
                fecha_lavado=fecha_lavado,
                fecha_venc=fecha_vencimiento,
                hora_venc=hora_vencimiento,
                posicion_id=posicion_id,
            )

            guardar_fraccionamiento_lavado(donacion)
            messages.success(
                request,
                f"Lavado registrado correctamente. Código: {inventario.codigo_barras_lavado}."
            )

            return redirect('procesos:donacion_dashboard', donacion_id=donacion.id)

        except ValidationError as e:
            messages.error(
                request,
                e.messages[0] if hasattr(e, "messages") else str(e)
            )

        except Exception as e:
            messages.error(
                request,
                f"No se pudo registrar el lavado: {str(e)}"
            )

    return render(
        request,
        "procesamiento/lavado_form.html",
        {
            "bolsa": bolsa,
            "donacion": donacion,
            "extraccion": extraccion,
            "variantes": variantes,
            "equipos": equipos,
        }
    )


@login_required
@requiere_permiso('procesamiento:lavado_listar')
def lavado_listar(request):
    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    inventarios = InventarioLavado.objects.select_related(
        "bolsa_origen",
        "bolsa_origen__tipo_hemocomponente_fk",
        "bolsa_origen__id_grupo_sanguineo",
        "variante_hemocomponente",
        "tipo_hemocomponente",
        "id_grupo_sanguineo",
        "volumen",
    ).prefetch_related(
        "inventariounidad_set__estado_inventario_fk",
        "almacenamiento_set__tipo_posicion_fk__equipo_almacenamiento_fk",
    ).order_by("-id")

    if fecha_inicio:
        inventarios = inventarios.filter(fecha_lavado__gte=fecha_inicio)

    if fecha_fin:
        inventarios = inventarios.filter(fecha_lavado__lte=fecha_fin)

    variantes = VarianteHemocomponente.objects.select_related(
        "tipo_hemocomponente_fk"
    ).order_by(
        "tipo_hemocomponente_fk__codigo",
        "sufijo"
    )

    return render(
        request,
        "procesamiento/lavado_list.html",
        {
            "inventarios": inventarios,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
            "variantes": variantes,
        }
    )


@login_required
@requiere_permiso('procesamiento:lavado_panel')
def lavado_editar(request, inventario_id):
    inventario = get_object_or_404(InventarioLavado, id=inventario_id)

    if request.method == "POST":
        try:
            actualizar_inventario_lavado(
                inventario=inventario,
                variante_id=request.POST.get("variante_id"),
                cantidad=request.POST.get("cantidad"),
                lote=request.POST.get("lote", "").strip(),
                tubuladura=request.POST.get("tubuladura", "").strip(),
                fecha_lavado=request.POST.get("fecha_lavado"),
                fecha_venc=request.POST.get("fecha_vencimiento"),
                hora_venc=request.POST.get("hora_vencimiento") or None,
            )

            messages.success(request, "Lavado actualizado correctamente.")

        except Exception as e:
            messages.error(request, f"No se pudo actualizar el lavado: {str(e)}")

    return redirect("procesamiento:lavado_listar")


@login_required
@requiere_permiso('procesamiento:lavado_panel')
def lavado_eliminar(request, inventario_id):
    inventario = get_object_or_404(InventarioLavado, id=inventario_id)

    if request.method == "POST":
        try:
            eliminar_inventario_lavado(inventario)

            messages.success(request, "Lavado eliminado correctamente.")

        except Exception as e:
            messages.error(request, f"No se pudo eliminar el lavado: {str(e)}")

    return redirect("procesamiento:lavado_listar")


@login_required
@requiere_permiso('procesamiento:lavado_listar')
def lavado_etiqueta_pdf(request, inventario_id):
    inventario = get_object_or_404(
        InventarioLavado.objects.select_related(
            "bolsa_origen",
            "bolsa_origen__codigo_barra_padre_fk",
            "bolsa_origen__codigo_barra_padre_fk__donacion_fk",
            "tipo_hemocomponente",
            "id_grupo_sanguineo",
            "volumen",
            "variante_hemocomponente",
        ),
        id=inventario_id
    )

    datos = obtener_datos_desde_inventario_lavado(inventario)

    return generar_pdf_etiqueta_hemocomponente(datos)


@login_required
@requiere_permiso('procesamiento:lavado_listar')
def lavado_codigo_barra_imprimir(request, inventario_id):
    inventario = get_object_or_404(
        InventarioLavado.objects.select_related(
            "tipo_hemocomponente",
            "id_grupo_sanguineo",
            "volumen",
        ),
        id=inventario_id
    )

    return render(
        request,
        "procesamiento/lavado_codigo_barra.html",
        {
            "inventario": inventario
        }
    )


# ══════════════════════════════════════════════════════════════════
#  SANGRE TOTAL RECONSTITUIDA (STR)
# ══════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('procesamiento:str_panel')
def str_panel(request):
    """Panel principal de STR: búsqueda de las dos bolsas + formulario de registro."""
    bolsas_habilitadas = BolsaHija.objects.select_related(
        "codigo_barra_padre_fk",
        "codigo_barra_padre_fk__donacion_fk",
        "id_grupo_sanguineo",
        "tipo_hemocomponente_fk",
        "volumen_fk",
    ).filter(
        resultado="CONCLUIDO",
        descarte=False
    ).order_by("-id")[:200]

    variantes = VarianteHemocomponente.objects.select_related(
        "tipo_hemocomponente_fk"
    ).order_by("tipo_hemocomponente_fk__codigo", "sufijo")

    equipos = EquipoAlmacenamiento.objects.all().order_by("descripcion")

    if request.method == "POST":
        try:
            bolsa_globulos_id = request.POST.get("bolsa_globulos_id")
            bolsa_plasma_id   = request.POST.get("bolsa_plasma_id")
            variante_id       = request.POST.get("variante_id")
            cantidad          = request.POST.get("cantidad")
            lote              = request.POST.get("lote", "").strip()
            tubuladura        = request.POST.get("tubuladura", "").strip()
            fecha_recon       = request.POST.get("fecha_reconstitucion")
            hora_recon        = request.POST.get("hora_reconstitucion") or None
            fecha_venc        = request.POST.get("fecha_vencimiento")
            hora_venc         = request.POST.get("hora_vencimiento") or None
            posicion_id       = request.POST.get("posicion_id") or None

            if not bolsa_globulos_id:
                raise ValidationError("Debe seleccionar la Bolsa de Glóbulos Rojos (GR).")
            if not bolsa_plasma_id:
                raise ValidationError("Debe seleccionar la Bolsa de Plasma (PFC).")
            if not variante_id:
                raise ValidationError("Debe seleccionar una variante.")

            bolsa_globulos = BolsaHija.objects.get(id=bolsa_globulos_id)
            bolsa_plasma   = BolsaHija.objects.get(id=bolsa_plasma_id)
            variante = VarianteHemocomponente.objects.select_related(
                "tipo_hemocomponente_fk"
            ).get(id=variante_id)

            inventario = registrar_inventario_str(
                bolsa_globulos=bolsa_globulos,
                bolsa_plasma=bolsa_plasma,
                variante=variante,
                cantidad=cantidad,
                lote=lote,
                tubuladura=tubuladura,
                fecha_recon=fecha_recon,
                hora_recon=hora_recon,
                fecha_venc=fecha_venc,
                hora_venc=hora_venc,
                posicion_id=posicion_id,
            )

            donacion_str = bolsa_globulos.codigo_barra_padre_fk.donacion_fk
            guardar_fraccionamiento_str(donacion_str)
            messages.success(
                request,
                f"STR registrado correctamente. Código: {inventario.codigo_barras_str}."
            )
            return redirect('procesos:donacion_dashboard', donacion_id=donacion_str.id)

        except ValidationError as e:
            messages.error(request, e.messages[0] if hasattr(e, "messages") else str(e))
        except Exception as e:
            messages.error(request, f"No se pudo registrar el STR: {str(e)}")

    return render(
        request,
        "procesamiento/str_panel.html",
        {
            "bolsas_habilitadas": bolsas_habilitadas,
            "variantes": variantes,
            "equipos": equipos,
        }
    )


@login_required
def str_buscar_bolsa(request):
    """AJAX: busca una bolsa hija por código y devuelve sus datos para rellenar el panel."""
    codigo = request.GET.get("codigo", "").strip()

    if not codigo:
        return JsonResponse({"ok": False, "error": "Ingrese un código."}, status=400)

    bolsa, error = buscar_bolsa_hija_habilitada(codigo)

    if error:
        return JsonResponse({"ok": False, "error": error}, status=404)

    donacion  = bolsa.codigo_barra_padre_fk.donacion_fk
    extraccion = donacion.extraccion_set.first()

    return JsonResponse({
        "ok": True,
        "bolsa": {
            "id":                bolsa.id,
            "codigo_hijo":       bolsa.codigo_hijo,
            "tipo_hemocomponente": str(bolsa.tipo_hemocomponente_fk),
            "grupo_sanguineo":   str(bolsa.id_grupo_sanguineo),
            "volumen":           str(bolsa.volumen_fk),
            "vencimiento":       bolsa.fecha_vencimiento.strftime("%d/%m/%Y") if bolsa.fecha_vencimiento else "-",
            "lote":              extraccion.lote if extraccion else "-",
            "tubuladura":        extraccion.numero_tubuladura if extraccion else "-",
        }
    })


@login_required
@requiere_permiso('procesamiento:str_listar')
def str_listar(request):
    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin    = request.GET.get("fecha_fin")

    inventarios = InventarioStr.objects.select_related(
        "bolsa_globulos",
        "bolsa_globulos__tipo_hemocomponente_fk",
        "bolsa_globulos__id_grupo_sanguineo",
        "bolsa_plasma",
        "bolsa_plasma__tipo_hemocomponente_fk",
        "variante_hemocomponente",
        "tipo_hemocomponente",
        "id_grupo_sanguineo",
        "volumen",
    ).prefetch_related(
        "inventariounidad_set__estado_inventario_fk",
        "almacenamiento_set__tipo_posicion_fk__equipo_almacenamiento_fk",
    ).order_by("-id")

    if fecha_inicio:
        inventarios = inventarios.filter(fecha_reconstitucion__gte=fecha_inicio)
    if fecha_fin:
        inventarios = inventarios.filter(fecha_reconstitucion__lte=fecha_fin)

    variantes = VarianteHemocomponente.objects.select_related(
        "tipo_hemocomponente_fk"
    ).order_by("tipo_hemocomponente_fk__codigo", "sufijo")

    return render(
        request,
        "procesamiento/str_list.html",
        {
            "inventarios": inventarios,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
            "variantes": variantes,
        }
    )


@login_required
@requiere_permiso('procesamiento:str_panel')
def str_editar(request, inventario_id):
    inventario = get_object_or_404(InventarioStr, id=inventario_id)

    if request.method == "POST":
        try:
            actualizar_inventario_str(
                inventario=inventario,
                variante_id=request.POST.get("variante_id"),
                cantidad=request.POST.get("cantidad"),
                lote=request.POST.get("lote", "").strip(),
                tubuladura=request.POST.get("tubuladura", "").strip(),
                fecha_recon=request.POST.get("fecha_reconstitucion"),
                hora_recon=request.POST.get("hora_reconstitucion") or None,
                fecha_venc=request.POST.get("fecha_vencimiento"),
                hora_venc=request.POST.get("hora_vencimiento") or None,
            )
            messages.success(request, "STR actualizado correctamente.")
        except Exception as e:
            messages.error(request, f"No se pudo actualizar el STR: {str(e)}")

    return redirect("procesamiento:str_listar")


@login_required
@requiere_permiso('procesamiento:str_panel')
def str_eliminar(request, inventario_id):
    inventario = get_object_or_404(InventarioStr, id=inventario_id)

    if request.method == "POST":
        try:
            eliminar_inventario_str(inventario)
            messages.success(request, "STR eliminado correctamente.")
        except Exception as e:
            messages.error(request, f"No se pudo eliminar el STR: {str(e)}")

    return redirect("procesamiento:str_listar")


@login_required
@requiere_permiso('procesamiento:str_listar')
def str_etiqueta_pdf(request, inventario_id):
    inventario = get_object_or_404(
        InventarioStr.objects.select_related(
            "bolsa_globulos",
            "bolsa_globulos__codigo_barra_padre_fk",
            "bolsa_globulos__codigo_barra_padre_fk__donacion_fk",
            "tipo_hemocomponente",
            "id_grupo_sanguineo",
            "volumen",
            "variante_hemocomponente",
        ),
        id=inventario_id
    )

    datos = obtener_datos_desde_inventario_str(inventario)
    return generar_pdf_etiqueta_hemocomponente(datos)


@login_required
@requiere_permiso('procesamiento:str_listar')
def str_codigo_barra_imprimir(request, inventario_id):
    inventario = get_object_or_404(
        InventarioStr.objects.select_related(
            "tipo_hemocomponente",
            "id_grupo_sanguineo",
            "volumen",
        ),
        id=inventario_id
    )

    return render(
        request,
        "procesamiento/str_codigo_barra.html",
        {"inventario": inventario}
    )


# ── Módulo de Almacenamiento de Procesamiento ────────────────────────────────

@login_required
@requiere_permiso('procesamiento:almacenamiento_panel')
def almacenamiento_panel(request):
    """Lista unificada de todas las unidades (BolsaHija + pediátrico/lavado/STR) sin ubicación."""
    ids_bolsa = Almacenamiento.objects.filter(
        bolsa_hija_fk__isnull=False, fecha_liberacion__isnull=True
    ).values_list('bolsa_hija_fk_id', flat=True)
    ids_ped = Almacenamiento.objects.filter(
        inventario_pediatrico_fk__isnull=False, fecha_liberacion__isnull=True
    ).values_list('inventario_pediatrico_fk_id', flat=True)
    ids_lav = Almacenamiento.objects.filter(
        inventario_lavado_fk__isnull=False, fecha_liberacion__isnull=True
    ).values_list('inventario_lavado_fk_id', flat=True)
    ids_str = Almacenamiento.objects.filter(
        inventario_str_fk__isnull=False, fecha_liberacion__isnull=True
    ).values_list('inventario_str_fk_id', flat=True)

    bolsas = BolsaHija.objects.exclude(id__in=ids_bolsa).select_related(
        'tipo_hemocomponente_fk', 'id_grupo_sanguineo', 'volumen_fk'
    ).order_by('-id')
    pediatricos = InventarioPediatrico.objects.exclude(id__in=ids_ped).select_related(
        'tipo_hemocomponente', 'id_grupo_sanguineo', 'volumen'
    ).order_by('-id')
    lavados = InventarioLavado.objects.exclude(id__in=ids_lav).select_related(
        'tipo_hemocomponente', 'id_grupo_sanguineo', 'volumen'
    ).order_by('-id')
    strs = InventarioStr.objects.exclude(id__in=ids_str).select_related(
        'tipo_hemocomponente', 'id_grupo_sanguineo', 'volumen'
    ).order_by('-id')

    unidades = []
    for b in bolsas:
        unidades.append({
            'tipo': 'bolsa_hija',
            'tipo_label': 'Fraccionamiento',
            'codigo': b.codigo_hijo,
            'hemocomponente': str(b.tipo_hemocomponente_fk),
            'grupo': str(b.id_grupo_sanguineo),
            'volumen': str(b.volumen_fk),
            'vencimiento': b.fecha_vencimiento,
            'url_asignar': reverse('procesamiento:almacenamiento_asignar', args=['bolsa_hija', b.id]),
        })
    for inv in pediatricos:
        unidades.append({
            'tipo': 'pediatrico',
            'tipo_label': 'Pediátrico',
            'codigo': inv.codigo_barras_pediatrico,
            'hemocomponente': str(inv.tipo_hemocomponente),
            'grupo': str(inv.id_grupo_sanguineo),
            'volumen': str(inv.volumen),
            'vencimiento': inv.fecha_vencimiento,
            'url_asignar': reverse('procesamiento:almacenamiento_asignar', args=['pediatrico', inv.id]),
        })
    for inv in lavados:
        unidades.append({
            'tipo': 'lavado',
            'tipo_label': 'Lavado',
            'codigo': inv.codigo_barras_lavado,
            'hemocomponente': str(inv.tipo_hemocomponente),
            'grupo': str(inv.id_grupo_sanguineo),
            'volumen': str(inv.volumen),
            'vencimiento': inv.fecha_vencimiento,
            'url_asignar': reverse('procesamiento:almacenamiento_asignar', args=['lavado', inv.id]),
        })
    for inv in strs:
        unidades.append({
            'tipo': 'str',
            'tipo_label': 'STR',
            'codigo': inv.codigo_barras_str,
            'hemocomponente': str(inv.tipo_hemocomponente),
            'grupo': str(inv.id_grupo_sanguineo),
            'volumen': str(inv.volumen),
            'vencimiento': inv.fecha_vencimiento,
            'url_asignar': reverse('procesamiento:almacenamiento_asignar', args=['str', inv.id]),
        })

    return render(request, 'procesamiento/almacenamiento_panel.html', {
        'unidades': unidades,
    })


@login_required
def almacenamiento_buscar_barcode(request):
    """AJAX: localiza una unidad (cualquier tipo) por código de barras."""
    codigo = request.GET.get('codigo', '').strip()
    if not codigo:
        return JsonResponse({'ok': False, 'error': 'Ingrese un código.'}, status=400)

    candidatos = [
        (BolsaHija,           'codigo_hijo',             'bolsa_hija', 'bolsa_hija_fk'),
        (InventarioPediatrico, 'codigo_barras_pediatrico', 'pediatrico', 'inventario_pediatrico_fk'),
        (InventarioLavado,     'codigo_barras_lavado',     'lavado',     'inventario_lavado_fk'),
        (InventarioStr,        'codigo_barras_str',        'str',        'inventario_str_fk'),
    ]
    for Modelo, campo_codigo, tipo, campo_alm in candidatos:
        inv = Modelo.objects.filter(**{campo_codigo: codigo}).first()
        if inv:
            tiene_alm = Almacenamiento.objects.filter(
                **{campo_alm: inv}, fecha_liberacion__isnull=True
            ).exists()
            if tiene_alm:
                return JsonResponse({'ok': False, 'error': 'Esta unidad ya tiene almacenamiento asignado.'})
            return JsonResponse({'ok': True, 'redirect_url':
                reverse('procesamiento:almacenamiento_asignar', args=[tipo, inv.id])})

    return JsonResponse(
        {'ok': False, 'error': f'No se encontró ninguna unidad con código: {codigo}'},
        status=404
    )


@login_required
@requiere_permiso('procesamiento:almacenamiento_panel')
def almacenamiento_asignar(request, tipo, objeto_id):
    """Muestra y procesa el formulario de asignación de equipo + posición."""
    TIPO_MAP = {
        'bolsa_hija': (BolsaHija,           'codigo_hijo',             'Fraccionamiento'),
        'pediatrico': (InventarioPediatrico, 'codigo_barras_pediatrico', 'Pediátrico'),
        'lavado':     (InventarioLavado,     'codigo_barras_lavado',     'Lavado'),
        'str':        (InventarioStr,        'codigo_barras_str',        'STR'),
    }
    if tipo not in TIPO_MAP:
        from django.http import Http404
        raise Http404

    Modelo, campo_codigo, tipo_label = TIPO_MAP[tipo]
    objeto = get_object_or_404(Modelo, id=objeto_id)
    equipos = EquipoAlmacenamiento.objects.all().order_by('descripcion')
    codigo = getattr(objeto, campo_codigo)

    # Campos polimórficos: BolsaHija usa sufijo _fk, los demás no
    if tipo == 'bolsa_hija':
        hemocomponente = str(objeto.tipo_hemocomponente_fk)
        volumen = str(objeto.volumen_fk)
    else:
        hemocomponente = str(objeto.tipo_hemocomponente)
        volumen = str(objeto.volumen)

    if request.method == 'POST':
        posicion_id = request.POST.get('posicion_id')
        if not posicion_id:
            messages.error(request, 'Debe seleccionar una posición.')
        else:
            try:
                with transaction.atomic():
                    posicion = TipoPosicion.objects.select_for_update().get(
                        id=posicion_id, ocupada=False
                    )
                    validar_unidad_sin_almacenamiento_activo(objeto, tipo)
                    validar_posicion_libre(posicion)
                    crear_almacenamiento(objeto, tipo, posicion)
                    donacion_alm = _resolver_donacion_desde_objeto(objeto, tipo)
                    if donacion_alm:
                        guardar_almacenamiento(donacion_alm)
                messages.success(
                    request,
                    f'Unidad almacenada correctamente — '
                    f'Equipo: {posicion.equipo_almacenamiento_fk}, '
                    f'Fila {posicion.fila} - Col {posicion.columna}.'
                )
                return redirect('procesamiento:almacenamiento_panel')
            except TipoPosicion.DoesNotExist:
                messages.error(request, 'La posición seleccionada ya no está disponible.')
            except ValidationError as e:
                messages.error(request, e.messages[0] if hasattr(e, 'messages') else str(e))
            except Exception as e:
                messages.error(request, f'Error al asignar almacenamiento: {str(e)}')

    return render(request, 'procesamiento/almacenamiento_form.html', {
        'codigo': codigo,
        'tipo': tipo,
        'tipo_label': tipo_label,
        'hemocomponente': hemocomponente,
        'volumen': volumen,
        'grupo': str(objeto.id_grupo_sanguineo),
        'vencimiento': objeto.fecha_vencimiento,
        'equipos': equipos,
    })


def _resolver_donacion_desde_objeto(objeto, tipo):
    try:
        if tipo == 'bolsa_hija':
            return objeto.codigo_barra_padre_fk.donacion_fk
        elif tipo == 'pediatrico':
            return objeto.proceso_pediatrico.bolsa_madre_origen.codigo_barra_padre_fk.donacion_fk
        elif tipo == 'lavado':
            return objeto.bolsa_origen.codigo_barra_padre_fk.donacion_fk
        elif tipo == 'str':
            return objeto.bolsa_globulos.codigo_barra_padre_fk.donacion_fk
    except Exception:
        return None


def _resolver_unidad_desde_alm(alm):
    """Devuelve (objeto, tipo, campo_codigo) a partir de un Almacenamiento activo."""
    if alm.bolsa_hija_fk_id:
        return alm.bolsa_hija_fk, 'bolsa_hija', 'codigo_hijo'
    if alm.inventario_pediatrico_fk_id:
        return alm.inventario_pediatrico_fk, 'pediatrico', 'codigo_barras_pediatrico'
    if alm.inventario_lavado_fk_id:
        return alm.inventario_lavado_fk, 'lavado', 'codigo_barras_lavado'
    if alm.inventario_str_fk_id:
        return alm.inventario_str_fk, 'str', 'codigo_barras_str'
    return None, None, None


def _info_unidad(objeto, tipo):
    """Devuelve dict con hemocomponente/volumen resueltos para ambos patrones de campo."""
    if tipo == 'bolsa_hija':
        return str(objeto.tipo_hemocomponente_fk), str(objeto.volumen_fk)
    return str(objeto.tipo_hemocomponente), str(objeto.volumen)


@login_required
@requiere_permiso('procesamiento:almacenamiento_listar')
def almacenamiento_listar(request):
    """Lista todas las unidades que ya tienen almacenamiento activo (los 4 tipos)."""
    from django.db.models import Q

    TIPO_LABELS = {
        'bolsa_hija': 'Fraccionamiento',
        'pediatrico': 'Pediátrico',
        'lavado': 'Lavado',
        'str': 'STR',
    }

    alms = (
        Almacenamiento.objects
        .filter(fecha_liberacion__isnull=True)
        .filter(
            Q(bolsa_hija_fk__isnull=False) |
            Q(inventario_pediatrico_fk__isnull=False) |
            Q(inventario_lavado_fk__isnull=False) |
            Q(inventario_str_fk__isnull=False)
        )
        .select_related(
            'tipo_posicion_fk',
            'tipo_posicion_fk__equipo_almacenamiento_fk',
            'bolsa_hija_fk',
            'bolsa_hija_fk__tipo_hemocomponente_fk',
            'bolsa_hija_fk__id_grupo_sanguineo',
            'bolsa_hija_fk__volumen_fk',
            'inventario_pediatrico_fk',
            'inventario_pediatrico_fk__tipo_hemocomponente',
            'inventario_pediatrico_fk__id_grupo_sanguineo',
            'inventario_pediatrico_fk__volumen',
            'inventario_lavado_fk',
            'inventario_lavado_fk__tipo_hemocomponente',
            'inventario_lavado_fk__id_grupo_sanguineo',
            'inventario_lavado_fk__volumen',
            'inventario_str_fk',
            'inventario_str_fk__tipo_hemocomponente',
            'inventario_str_fk__id_grupo_sanguineo',
            'inventario_str_fk__volumen',
        )
        .order_by('-id')
    )

    registros = []
    for alm in alms:
        objeto, tipo, campo_codigo = _resolver_unidad_desde_alm(alm)
        if not objeto:
            continue
        hemocomponente, volumen = _info_unidad(objeto, tipo)
        registros.append({
            'alm_id': alm.id,
            'tipo': tipo,
            'tipo_label': TIPO_LABELS[tipo],
            'codigo': getattr(objeto, campo_codigo),
            'hemocomponente': hemocomponente,
            'grupo': str(objeto.id_grupo_sanguineo),
            'volumen': volumen,
            'vencimiento': objeto.fecha_vencimiento,
            'equipo': str(alm.tipo_posicion_fk.equipo_almacenamiento_fk),
            'posicion': f'Fila {alm.tipo_posicion_fk.fila} - Col {alm.tipo_posicion_fk.columna}',
            'fecha_registro': alm.fecha_registro if hasattr(alm, 'fecha_registro') else None,
        })

    return render(request, 'procesamiento/almacenamiento_list.html', {
        'registros': registros,
    })


@login_required
@requiere_permiso('procesamiento:almacenamiento_listar')
def almacenamiento_editar(request, alm_id):
    """Cambia la posición física de una unidad ya almacenada."""
    alm = get_object_or_404(Almacenamiento, id=alm_id, fecha_liberacion__isnull=True)
    objeto, tipo, campo_codigo = _resolver_unidad_desde_alm(alm)
    if not objeto:
        from django.http import Http404
        raise Http404

    TIPO_LABELS = {
        'bolsa_hija': 'Fraccionamiento',
        'pediatrico': 'Pediátrico',
        'lavado': 'Lavado',
        'str': 'STR',
    }
    tipo_label = TIPO_LABELS[tipo]
    codigo = getattr(objeto, campo_codigo)
    hemocomponente, volumen = _info_unidad(objeto, tipo)
    equipos = EquipoAlmacenamiento.objects.all().order_by('descripcion')
    posicion_actual = f'Equipo: {alm.tipo_posicion_fk.equipo_almacenamiento_fk} — Fila {alm.tipo_posicion_fk.fila} - Col {alm.tipo_posicion_fk.columna}'

    if request.method == 'POST':
        posicion_id = request.POST.get('posicion_id')
        if not posicion_id:
            messages.error(request, 'Debe seleccionar una nueva posición.')
        else:
            try:
                with transaction.atomic():
                    nueva_posicion = TipoPosicion.objects.select_for_update().get(
                        id=posicion_id, ocupada=False
                    )
                    validar_posicion_libre(nueva_posicion)
                    liberar_almacenamiento(objeto, tipo)
                    crear_almacenamiento(objeto, tipo, nueva_posicion)
                messages.success(
                    request,
                    f'Ubicación actualizada — '
                    f'Equipo: {nueva_posicion.equipo_almacenamiento_fk}, '
                    f'Fila {nueva_posicion.fila} - Col {nueva_posicion.columna}.'
                )
                return redirect('procesamiento:almacenamiento_listar')
            except TipoPosicion.DoesNotExist:
                messages.error(request, 'La posición seleccionada ya no está disponible.')
            except ValidationError as e:
                messages.error(request, e.messages[0] if hasattr(e, 'messages') else str(e))
            except Exception as e:
                messages.error(request, f'Error al reubicar: {str(e)}')

    return render(request, 'procesamiento/almacenamiento_form.html', {
        'codigo': codigo,
        'tipo': tipo,
        'tipo_label': tipo_label,
        'hemocomponente': hemocomponente,
        'volumen': volumen,
        'grupo': str(objeto.id_grupo_sanguineo),
        'vencimiento': objeto.fecha_vencimiento,
        'equipos': equipos,
        'es_edicion': True,
        'posicion_actual': posicion_actual,
        'alm_id': alm_id,
    })


@login_required
@requiere_permiso('procesamiento:almacenamiento_listar')
def almacenamiento_liberar(request, alm_id):
    """POST: libera el almacenamiento → la unidad vuelve a la lista de pendientes."""
    if request.method != 'POST':
        return redirect('procesamiento:almacenamiento_listar')

    alm = get_object_or_404(Almacenamiento, id=alm_id, fecha_liberacion__isnull=True)
    objeto, tipo, campo_codigo = _resolver_unidad_desde_alm(alm)
    if objeto:
        codigo = getattr(objeto, campo_codigo)
        liberar_almacenamiento(objeto, tipo)
        messages.warning(
            request,
            f'Unidad {codigo} devuelta al listado de pendientes. Debe asignarle una nueva ubicación.'
        )
    return redirect('procesamiento:almacenamiento_listar')
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from panel.utils.permisos import requiere_permiso
from django.core.serializers.json import DjangoJSONEncoder
from django.shortcuts import render, redirect, get_object_or_404

from configuracion.models import PlantillaEtiquetaHemocomponente, TipoAnticoagulante
from configuracion.forms import (
    PlantillaEtiquetaHemocomponenteForm,
    TipoAnticoagulanteForm,
)

from configuracion.models import BloqueEtiquetaHemocomponente
from configuracion.forms import BloqueEtiquetaHemocomponenteForm


@login_required
@requiere_permiso('configuracion:etiqueta_config_listar')
def etiqueta_config_listar(request):
    plantillas = PlantillaEtiquetaHemocomponente.objects.select_related(
        "tipo_anticoagulante_fk"
    ).order_by("-id")

    return render(
        request,
        "configuracion/etiqueta_config_list.html",
        {
            "plantillas": plantillas
        }
    )


@login_required
@requiere_permiso('configuracion:etiqueta_config_listar')
def etiqueta_config_crear(request):
    if request.method == "POST":
        form = PlantillaEtiquetaHemocomponenteForm(request.POST, request.FILES)

        if form.is_valid():
            plantilla = form.save(commit=False)

            if plantilla.activo:
                PlantillaEtiquetaHemocomponente.objects.update(activo=False)

            plantilla.save()

            messages.success(request, "Plantilla de etiqueta creada correctamente.")
            return redirect("configuracion:etiqueta_config_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = PlantillaEtiquetaHemocomponenteForm()

    return render(
        request,
        "configuracion/etiqueta_config_form.html",
        {
            "form": form,
            "titulo": "Crear Plantilla de Etiqueta",
            "boton": "Guardar Plantilla"
        }
    )


@login_required
@requiere_permiso('configuracion:etiqueta_config_listar')
def etiqueta_config_editar(request, pk):
    plantilla = get_object_or_404(PlantillaEtiquetaHemocomponente, pk=pk)

    if request.method == "POST":
        form = PlantillaEtiquetaHemocomponenteForm(
            request.POST,
            request.FILES,
            instance=plantilla
        )

        if form.is_valid():
            plantilla = form.save(commit=False)

            if plantilla.activo:
                PlantillaEtiquetaHemocomponente.objects.exclude(
                    id=plantilla.id
                ).update(activo=False)

            plantilla.save()

            messages.success(request, "Plantilla de etiqueta modificada correctamente.")
            return redirect("configuracion:etiqueta_config_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = PlantillaEtiquetaHemocomponenteForm(instance=plantilla)

    return render(
        request,
        "configuracion/etiqueta_config_form.html",
        {
            "form": form,
            "titulo": "Editar Plantilla de Etiqueta",
            "boton": "Guardar Cambios"
        }
    )


@login_required
@requiere_permiso('configuracion:etiqueta_config_listar')
def etiqueta_config_activar(request, pk):
    plantilla = get_object_or_404(PlantillaEtiquetaHemocomponente, pk=pk)

    PlantillaEtiquetaHemocomponente.objects.update(activo=False)

    plantilla.activo = True
    plantilla.save(update_fields=["activo"])

    messages.success(request, "Plantilla activada correctamente.")
    return redirect("configuracion:etiqueta_config_listar")


@login_required
@requiere_permiso('configuracion:anticoagulante_listar')
def anticoagulante_listar(request):
    anticoagulantes = TipoAnticoagulante.objects.order_by("nombre")

    return render(
        request,
        "configuracion/anticoagulante_list.html",
        {
            "anticoagulantes": anticoagulantes
        }
    )


@login_required
@requiere_permiso('configuracion:anticoagulante_listar')
def anticoagulante_crear(request):
    if request.method == "POST":
        form = TipoAnticoagulanteForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, "Tipo de anticoagulante creado correctamente.")
            return redirect("configuracion:anticoagulante_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = TipoAnticoagulanteForm()

    return render(
        request,
        "configuracion/anticoagulante_form.html",
        {
            "form": form,
            "titulo": "Crear Tipo de Anticoagulante",
            "boton": "Guardar"
        }
    )


@login_required
@requiere_permiso('configuracion:anticoagulante_listar')
def anticoagulante_editar(request, pk):
    anticoagulante = get_object_or_404(TipoAnticoagulante, pk=pk)

    if request.method == "POST":
        form = TipoAnticoagulanteForm(request.POST, instance=anticoagulante)

        if form.is_valid():
            form.save()
            messages.success(request, "Tipo de anticoagulante modificado correctamente.")
            return redirect("configuracion:anticoagulante_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = TipoAnticoagulanteForm(instance=anticoagulante)

    return render(
        request,
        "configuracion/anticoagulante_form.html",
        {
            "form": form,
            "titulo": "Editar Tipo de Anticoagulante",
            "boton": "Guardar Cambios"
        }
    )


@login_required
@requiere_permiso('configuracion:etiqueta_config_listar')
def etiqueta_bloques_listar(request, plantilla_id):
    plantilla = get_object_or_404(
        PlantillaEtiquetaHemocomponente,
        id=plantilla_id
    )

    bloques = plantilla.bloques.all().order_by("orden", "id")

    return render(
        request,
        "configuracion/etiqueta_bloques_list.html",
        {
            "plantilla": plantilla,
            "bloques": bloques,
        }
    )


@login_required
@requiere_permiso('configuracion:etiqueta_config_listar')
def etiqueta_bloque_crear(request, plantilla_id):
    plantilla = get_object_or_404(
        PlantillaEtiquetaHemocomponente,
        id=plantilla_id
    )

    if request.method == "POST":
        form = BloqueEtiquetaHemocomponenteForm(request.POST)

        if form.is_valid():
            bloque = form.save(commit=False)
            bloque.plantilla_fk = plantilla
            bloque.save()

            messages.success(request, "Bloque creado correctamente.")
            return redirect(
                "configuracion:etiqueta_bloques_listar",
                plantilla.id
            )
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = BloqueEtiquetaHemocomponenteForm()

    return render(
        request,
        "configuracion/etiqueta_bloque_form.html",
        {
            "form": form,
            "plantilla": plantilla,
            "titulo": "Crear Bloque de Etiqueta",
            "boton": "Guardar Bloque",
        }
    )


@login_required
@requiere_permiso('configuracion:etiqueta_config_listar')
def etiqueta_bloque_editar(request, pk):
    bloque = get_object_or_404(
        BloqueEtiquetaHemocomponente,
        id=pk
    )

    plantilla = bloque.plantilla_fk

    if request.method == "POST":
        form = BloqueEtiquetaHemocomponenteForm(
            request.POST,
            instance=bloque
        )

        if form.is_valid():
            form.save()
            messages.success(request, "Bloque modificado correctamente.")
            return redirect(
                "configuracion:etiqueta_bloques_listar",
                plantilla.id
            )
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = BloqueEtiquetaHemocomponenteForm(instance=bloque)

    return render(
        request,
        "configuracion/etiqueta_bloque_form.html",
        {
            "form": form,
            "plantilla": plantilla,
            "titulo": "Editar Bloque de Etiqueta",
            "boton": "Guardar Cambios",
        }
    )


@login_required
@requiere_permiso('configuracion:etiqueta_config_listar')
def etiqueta_bloque_eliminar(request, pk):
    bloque = get_object_or_404(
        BloqueEtiquetaHemocomponente,
        id=pk
    )

    plantilla_id = bloque.plantilla_fk_id

    if request.method == "POST":
        bloque.delete()
        messages.success(request, "Bloque eliminado correctamente.")

    return redirect(
        "configuracion:etiqueta_bloques_listar",
        plantilla_id
    )


@login_required
@requiere_permiso('configuracion:etiqueta_config_listar')
def etiqueta_crear_bloques_base(request, plantilla_id):
    plantilla = get_object_or_404(
        PlantillaEtiquetaHemocomponente,
        id=plantilla_id
    )

    if plantilla.bloques.exists():
        messages.warning(
            request,
            "La plantilla ya tiene bloques. Elimine los existentes si desea regenerarlos."
        )
        return redirect(
            "configuracion:etiqueta_bloques_listar",
            plantilla.id
        )

    A = float(plantilla.ancho_mm)  # 75

    bloques_base = [
        # ═══════════════ CABECERA (0 – 6 mm) ═══════════════
        {
            "orden": 1, "nombre": "Logo",
            "tipo_bloque": "LOGO",
            "x_mm": 2, "y_mm": 0.5, "ancho_mm": 10, "alto_mm": 5.5,
        },
        {
            "orden": 2, "nombre": "Título institución",
            "tipo_bloque": "TEXTO_FIJO",
            "texto_fijo": plantilla.titulo,
            "x_mm": 12, "y_mm": 1, "ancho_mm": A - 14, "alto_mm": 5,
            "tamano_fuente": 11, "negrita": True, "alineacion": "CENTRO",
        },

        # ═══════════════ CÓDIGO DE BOLSA (6 – 18 mm) ═══════════════
        {
            "orden": 3, "nombre": "Caja código de bolsa",
            "tipo_bloque": "CAJA",
            "x_mm": 2, "y_mm": 6, "ancho_mm": A - 4, "alto_mm": 12,
        },
        {
            "orden": 4, "nombre": "Rótulo Código de Bolsa",
            "tipo_bloque": "TEXTO_FIJO",
            "texto_fijo": "Código de Bolsa:",
            "x_mm": 3, "y_mm": 7, "ancho_mm": 15, "alto_mm": 8,
            "tamano_fuente": 8, "negrita": True,
        },
        {
            "orden": 5, "nombre": "Código barras bolsa",
            "tipo_bloque": "CODIGO_BARRA",
            "campo_origen": "codigo",
            "x_mm": 19, "y_mm": 7, "ancho_mm": A - 23, "alto_mm": 7.5,
            "barcode_altura_mm": 6.5, "barcode_grosor": 0.25,
        },
        {
            "orden": 6, "nombre": "Código bolsa (texto)",
            "tipo_bloque": "CAMPO",
            "campo_origen": "codigo",
            "x_mm": 19, "y_mm": 14.6, "ancho_mm": A - 23, "alto_mm": 3,
            "tamano_fuente": 6, "alineacion": "CENTRO",
        },

        # ═══════════════ HEMOCOMPONENTE (18 – 33 mm) ═══════════════
        {
            "orden": 7, "nombre": "Caja hemocomponente",
            "tipo_bloque": "CAJA",
            "x_mm": 2, "y_mm": 18, "ancho_mm": A - 4, "alto_mm": 15,
        },
        {
            "orden": 8, "nombre": "Caja sigla (divisor)",
            "tipo_bloque": "CAJA",
            "x_mm": 2, "y_mm": 18, "ancho_mm": 16, "alto_mm": 15,
        },
        {
            "orden": 9, "nombre": "Sigla",
            "tipo_bloque": "CAMPO",
            "campo_origen": "sigla",
            "x_mm": 2.5, "y_mm": 20, "ancho_mm": 15, "alto_mm": 11,
            "tamano_fuente": 22, "negrita": True, "alineacion": "CENTRO",
        },
        {
            "orden": 10, "nombre": "Nombre hemocomponente",
            "tipo_bloque": "CAMPO",
            "campo_origen": "hemocomponente",
            "x_mm": 19, "y_mm": 19, "ancho_mm": A - 23, "alto_mm": 6,
            "tamano_fuente": 11, "negrita": True, "alineacion": "CENTRO",
        },
        {
            "orden": 11, "nombre": "Fecha vencimiento",
            "tipo_bloque": "CAMPO",
            "campo_origen": "fecha_vencimiento",
            "texto_fijo": "Venc.",
            "x_mm": 19, "y_mm": 26, "ancho_mm": A - 23, "alto_mm": 5.5,
            "tamano_fuente": 10, "negrita": True, "alineacion": "CENTRO",
        },

        # ═══════════════ NÚMERO EXTRACCIÓN (33 – 37.5 mm) ═══════════════
        {
            "orden": 12, "nombre": "Caja No. Extracción",
            "tipo_bloque": "CAJA",
            "x_mm": 2, "y_mm": 33, "ancho_mm": 36, "alto_mm": 4.5,
        },
        {
            "orden": 13, "nombre": "Número extracción",
            "tipo_bloque": "CAMPO",
            "campo_origen": "numero_extraccion",
            "texto_fijo": "No. Extrac.:",
            "x_mm": 3, "y_mm": 33.5, "ancho_mm": 34, "alto_mm": 3.8,
            "tamano_fuente": 8, "negrita": True,
        },

        # ═══════════════ DATOS DONACIÓN (37.5 – 51 mm) ═══════════════
        {
            "orden": 14, "nombre": "Caja datos donación",
            "tipo_bloque": "CAJA",
            "x_mm": 2, "y_mm": 37.5, "ancho_mm": 36, "alto_mm": 13.5,
        },
        {
            "orden": 15, "nombre": "Rótulo F. Donación",
            "tipo_bloque": "TEXTO_FIJO",
            "texto_fijo": "F. Donación:",
            "x_mm": 3, "y_mm": 38, "ancho_mm": 20, "alto_mm": 3.2,
            "tamano_fuente": 7, "negrita": True,
        },
        {
            "orden": 16, "nombre": "Fecha fraccionamiento",
            "tipo_bloque": "CAMPO",
            "campo_origen": "fecha_fraccionamiento",
            "x_mm": 3, "y_mm": 41.5, "ancho_mm": 34, "alto_mm": 3.5,
            "tamano_fuente": 8, "negrita": True,
        },
        {
            "orden": 17, "nombre": "Volumen",
            "tipo_bloque": "CAMPO",
            "campo_origen": "volumen",
            "texto_fijo": "VOLUMEN:",
            "x_mm": 3, "y_mm": 45, "ancho_mm": 34, "alto_mm": 3.5,
            "tamano_fuente": 8, "negrita": True,
        },
        {
            "orden": 18, "nombre": "Temperatura",
            "tipo_bloque": "CAMPO",
            "campo_origen": "temperatura",
            "texto_fijo": "ALMACENAR A:",
            "x_mm": 3, "y_mm": 48.5, "ancho_mm": 34, "alto_mm": 3.5,
            "tamano_fuente": 8, "negrita": True,
        },

        # ═══════════════ GRUPO SANGUÍNEO (caja derecha 33 – 51 mm) ═══════════════
        {
            "orden": 19, "nombre": "Caja grupo",
            "tipo_bloque": "CAJA",
            "x_mm": 38, "y_mm": 33, "ancho_mm": A - 40, "alto_mm": 18,
        },
        {
            "orden": 20, "nombre": "Grupo sanguíneo",
            "tipo_bloque": "CAMPO",
            "campo_origen": "grupo",
            "x_mm": 40, "y_mm": 34.5, "ancho_mm": A - 44, "alto_mm": 10,
            "tamano_fuente": 24, "negrita": True, "alineacion": "CENTRO",
            "mostrar_borde": True,
        },
        {
            "orden": 21, "nombre": "Texto Rh",
            "tipo_bloque": "CAMPO",
            "campo_origen": "grupo_rh",
            "x_mm": 39, "y_mm": 45.5, "ancho_mm": A - 42, "alto_mm": 5,
            "tamano_fuente": 10, "negrita": True, "alineacion": "CENTRO",
        },

        # ═══════════════ FENOTIPOS / ANTICUERPOS (51 – 61 mm) ═══════════════
        {
            "orden": 22, "nombre": "Caja fenotipos-anticuerpos",
            "tipo_bloque": "CAJA",
            "x_mm": 2, "y_mm": 51, "ancho_mm": A - 4, "alto_mm": 10,
        },
        {
            "orden": 23, "nombre": "Fenotipos",
            "tipo_bloque": "CAMPO",
            "campo_origen": "fenotipos",
            "texto_fijo": "Fenotipos:",
            "x_mm": 3, "y_mm": 51.5, "ancho_mm": A - 6, "alto_mm": 4.5,
            "tamano_fuente": 7, "negrita": True,
        },
        {
            "orden": 24, "nombre": "Anticuerpos irregulares",
            "tipo_bloque": "CAMPO",
            "campo_origen": "anticuerpos",
            "texto_fijo": "Anticuerpos Irregulares:",
            "x_mm": 3, "y_mm": 56, "ancho_mm": A - 6, "alto_mm": 4.5,
            "tamano_fuente": 7, "negrita": True,
        },

        # ═══════════════ SEROLOGÍA (61 – 68 mm) ═══════════════
        {
            "orden": 25, "nombre": "Caja serología",
            "tipo_bloque": "CAJA",
            "x_mm": 2, "y_mm": 61, "ancho_mm": A - 4, "alto_mm": 7,
        },
        {
            "orden": 26, "nombre": "Rótulo serología",
            "tipo_bloque": "TEXTO_FIJO",
            "texto_fijo": "Serología No reactiva para:",
            "x_mm": 3, "y_mm": 61.3, "ancho_mm": A - 6, "alto_mm": 3.2,
            "tamano_fuente": 6, "negrita": True,
        },
        {
            "orden": 27, "nombre": "Serología",
            "tipo_bloque": "CAMPO",
            "campo_origen": "serologia",
            "x_mm": 3, "y_mm": 64.5, "ancho_mm": A - 6, "alto_mm": 3.3,
            "tamano_fuente": 6, "negrita": True,
        },

        # ═══════════════ PRODUCTO / TUBULADURA / LOTE (68 – 79 mm) ═══════════════
        {
            "orden": 28, "nombre": "Caja producto completa",
            "tipo_bloque": "CAJA",
            "x_mm": 2, "y_mm": 68, "ancho_mm": A - 4, "alto_mm": 11,
        },
        {
            "orden": 29, "nombre": "Caja producto (divisor)",
            "tipo_bloque": "CAJA",
            "x_mm": 2, "y_mm": 68, "ancho_mm": 36, "alto_mm": 11,
        },
        {
            "orden": 30, "nombre": "Rótulo Prod. Nro",
            "tipo_bloque": "TEXTO_FIJO",
            "texto_fijo": "Prod. Nro:",
            "x_mm": 3, "y_mm": 68.4, "ancho_mm": 14, "alto_mm": 3,
            "tamano_fuente": 6,
        },
        {
            "orden": 31, "nombre": "Código barras producto",
            "tipo_bloque": "CODIGO_BARRA",
            "campo_origen": "codigo_producto",
            "x_mm": 3, "y_mm": 71.5, "ancho_mm": 34, "alto_mm": 7,
            "barcode_altura_mm": 5.5, "barcode_grosor": 0.2,
        },
        {
            "orden": 32, "nombre": "Tubuladura",
            "tipo_bloque": "CAMPO",
            "campo_origen": "tubuladura",
            "texto_fijo": "Tub.:",
            "x_mm": 40, "y_mm": 69.5, "ancho_mm": A - 44, "alto_mm": 4.5,
            "tamano_fuente": 10, "negrita": True,
        },
        {
            "orden": 33, "nombre": "Lote",
            "tipo_bloque": "CAMPO",
            "campo_origen": "lote",
            "texto_fijo": "Lote:",
            "x_mm": 40, "y_mm": 74, "ancho_mm": A - 44, "alto_mm": 4.5,
            "tamano_fuente": 10, "negrita": True,
        },

        # ═══════════════ ANTICOAGULANTE (79 – 83.5 mm) ═══════════════
        {
            "orden": 34, "nombre": "Tipo anticoagulante",
            "tipo_bloque": "CAMPO",
            "campo_origen": "anticoagulante",
            "texto_fijo": "Tipo de anticoagulante:",
            "x_mm": 2, "y_mm": 79, "ancho_mm": A - 4, "alto_mm": 4.5,
            "tamano_fuente": 7, "negrita": True, "mostrar_borde": True,
        },

        # ═══════════════ ADVERTENCIA (83.5 – 91 mm) ═══════════════
        {
            "orden": 35, "nombre": "Advertencia",
            "tipo_bloque": "CAMPO",
            "campo_origen": "advertencia",
            "x_mm": 2, "y_mm": 83.5, "ancho_mm": A - 4, "alto_mm": 7.5,
            "tamano_fuente": 5, "mostrar_borde": True,
        },

        # ═══════════════ PIE INSTITUCIONAL (91 – 95 mm) ═══════════════
        {
            "orden": 36, "nombre": "Pie institucional",
            "tipo_bloque": "CAMPO",
            "campo_origen": "pie",
            "x_mm": 2, "y_mm": 91, "ancho_mm": A - 4, "alto_mm": 4,
            "tamano_fuente": 5,
        },

        # ═══════════════ PARTE RECORTABLE (95 – 105 mm) ═══════════════
        {
            "orden": 37, "nombre": "Línea de corte",
            "tipo_bloque": "LINEA",
            "x_mm": 2, "y_mm": 95.2, "ancho_mm": A - 4, "alto_mm": 0.1,
        },
        {
            "orden": 38, "nombre": "Código barras recortable",
            "tipo_bloque": "CODIGO_BARRA",
            "campo_origen": "codigo",
            "x_mm": 4, "y_mm": 96, "ancho_mm": A - 8, "alto_mm": 6,
            "barcode_altura_mm": 5, "barcode_grosor": 0.25,
        },
        {
            "orden": 39, "nombre": "Código recortable (texto)",
            "tipo_bloque": "CAMPO",
            "campo_origen": "codigo",
            "x_mm": 4, "y_mm": 102, "ancho_mm": A - 8, "alto_mm": 3,
            "tamano_fuente": 6, "alineacion": "CENTRO",
        },
    ]

    for item in bloques_base:
        BloqueEtiquetaHemocomponente.objects.create(
            plantilla_fk=plantilla,
            **item
        )

    messages.success(request, "Bloques base creados correctamente.")
    return redirect(
        "configuracion:etiqueta_bloques_listar",
        plantilla.id
    )


@login_required
@requiere_permiso('configuracion:etiqueta_config_listar')
def etiqueta_editor(request, plantilla_id, bloque_id=None):
    plantilla = get_object_or_404(PlantillaEtiquetaHemocomponente, id=plantilla_id)
    bloques = plantilla.bloques.all().order_by("orden", "id")

    if not bloques.exists():
        messages.warning(
            request,
            "Esta plantilla no tiene bloques. Cree los bloques base o un bloque nuevo "
            "antes de usar el editor visual."
        )
        return redirect("configuracion:etiqueta_bloques_listar", plantilla.id)

    if bloque_id:
        bloque_activo = get_object_or_404(
            BloqueEtiquetaHemocomponente,
            id=bloque_id,
            plantilla_fk=plantilla
        )
    else:
        bloque_activo = bloques.first()

    if request.method == "POST":
        form = BloqueEtiquetaHemocomponenteForm(request.POST, instance=bloque_activo)

        if form.is_valid():
            form.save()
            messages.success(request, "Bloque modificado correctamente.")
            return redirect(
                "configuracion:etiqueta_editor_bloque",
                plantilla.id,
                bloque_activo.id
            )
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = BloqueEtiquetaHemocomponenteForm(instance=bloque_activo)

    bloques_data = [
        {
            "id": b.id,
            "nombre": b.nombre,
            "tipo_bloque": b.tipo_bloque,
            "campo_origen": b.campo_origen,
            "texto_fijo": b.texto_fijo,
            "x_mm": b.x_mm,
            "y_mm": b.y_mm,
            "ancho_mm": b.ancho_mm,
            "alto_mm": b.alto_mm,
            "tamano_fuente": b.tamano_fuente,
            "negrita": b.negrita,
            "alineacion": b.alineacion,
            "mostrar_borde": b.mostrar_borde,
            "barcode_altura_mm": b.barcode_altura_mm,
            "barcode_grosor": b.barcode_grosor,
            "activo": b.activo,
            "orden": b.orden,
        }
        for b in bloques
    ]

    return render(
        request,
        "configuracion/etiqueta_editor.html",
        {
            "plantilla": plantilla,
            "bloques": bloques,
            "bloque_activo": bloque_activo,
            "form": form,
            "bloques_json": json.dumps(bloques_data, cls=DjangoJSONEncoder),
            "escala_factor_sugerida": round(96 / 25.4, 4),
        }
    )
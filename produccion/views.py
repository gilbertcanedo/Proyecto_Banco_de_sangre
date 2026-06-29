
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404

from procesos.models import Donacion
from produccion.forms import CodigoBarraPadreForm
from produccion.models import CodigoBarraPadre
from produccion.services.produccion_service import (generar_codigo_barra_padre,generar_codigo_barra_padre_automatico)
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404

from produccion.models import CodigoBarraPadre


@login_required
def codigo_barra_padre_crear(request, donacion_id):
    donacion = get_object_or_404(Donacion, id=donacion_id)

    codigo_existente = CodigoBarraPadre.objects.filter(
        donacion_fk=donacion
    ).first()

    if codigo_existente:
        messages.info(
            request,
            "Esta donación ya tiene código de barra padre registrado."
        )
        return redirect(
            'procesos:donacion_dashboard',
            donacion_id=donacion.id
        )

    if request.method == 'POST':
        codigo = request.POST.get("codigo", "").strip()

        if not codigo:
            messages.error(
                request,
                "Debe ingresar o generar un código de barra padre."
            )
        else:
            try:
                generar_codigo_barra_padre(
                    donacion=donacion,
                    codigo=codigo
                )

                messages.success(
                    request,
                    "Código de barra padre registrado correctamente."
                )

                return redirect(
                    'procesos:donacion_dashboard',
                    donacion_id=donacion.id
                )

            except ValidationError as e:
                messages.error(request, e.messages[0])

            except Exception as e:
                messages.error(request, str(e))

    form = CodigoBarraPadreForm()

    return render(
        request,
        'produccion/codigo_barra_padre_form.html',
        {
            'form': form,
            'donacion': donacion
        }
    )


@login_required
def generar_codigo_barra_padre_ajax(request):
    try:
        codigo = generar_codigo_barra_padre_automatico()

        return JsonResponse({
            "ok": True,
            "codigo": codigo
        })

    except Exception as e:
        return JsonResponse({
            "ok": False,
            "error": str(e)
        }, status=400)
    


@login_required
def codigo_barra_padre_listar(request):
    codigos = CodigoBarraPadre.objects.select_related(
        'donacion_fk',
        'donacion_fk__donante_fk',
        'donacion_fk__tipo_donacion_fk',
        'donacion_fk__centro_donacion_fk',
        'donacion_fk__etapa_fk',
        'donacion_fk__estado_donacion_fk',
    ).order_by('-id')

    return render(
        request,
        'produccion/codigo_barra_padre_list.html',
        {
            'codigos': codigos
        }
    )


@login_required
def codigo_barra_padre_reimprimir(request, codigo_id):
    codigo = get_object_or_404(
        CodigoBarraPadre.objects.select_related(
            'donacion_fk',
            'donacion_fk__donante_fk',
            'donacion_fk__etapa_fk',
            'donacion_fk__estado_donacion_fk',
        ),
        id=codigo_id
    )

    return render(
        request,
        'produccion/codigo_barra_padre_reimprimir.html',
        {
            'codigo': codigo,
            'donacion': codigo.donacion_fk
        }
    )
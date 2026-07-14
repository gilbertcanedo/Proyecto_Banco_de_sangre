from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse, HttpResponseBadRequest
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from panel.utils.permisos import requiere_permiso

HOJAS_CONFIG = {
    'produccion': {
        'nombre': 'Produccion y Distribucion',
        'service': 'produccion_distribucion',
        'icono': 'fa-tint',
    },
    'grupo_sanguineo': {
        'nombre': 'Grupo Sanguineo',
        'service': 'grupo_sanguineo',
        'icono': 'fa-droplet',
    },
    'descarte': {
        'nombre': 'Descarte',
        'service': 'descarte',
        'icono': 'fa-trash',
    },
    'uso': {
        'nombre': 'Uso de Hemocomponentes',
        'service': 'uso_hemocomponentes',
        'icono': 'fa-hospital-o',
    },
    'tamizaje_serologico': {
        'nombre': 'Tamizaje Serologico',
        'service': 'tamizaje_serologico',
        'icono': 'fa-vial',
    },
    'tipificacion': {
        'nombre': 'Tipificacion de Donantes',
        'service': 'tipificacion',
        'icono': 'fa-users',
    },
    'tamizaje_intra': {
        'nombre': 'Tamizaje Clinico Intramural',
        'service': 'tamizaje_clinico_intra',
        'icono': 'fa-stethoscope',
    },
    'tamizaje_extra': {
        'nombre': 'Tamizaje Clinico Extramural',
        'service': 'tamizaje_clinico_extra',
        'icono': 'fa-stethoscope',
    },
    'total_extraccion': {
        'nombre': 'Total de Extraccion',
        'service': 'total_extraccion',
        'icono': 'fa-medkit',
    },
}

HOJAS_PENDIENTES = [
    {'clave': 'aferesis_clinico', 'nombre': 'Tamizaje Clinico Aferesis'},
    {'clave': 'quimioluminiscencia', 'nombre': 'Quimioluminiscencia'},
    {'clave': 'irradiado', 'nombre': 'Irradiado y Filtrados'},
    {'clave': 'autoexclusion', 'nombre': 'Autoexclusion'},
    {'clave': 'reacciones', 'nombre': 'Reacciones Adversas'},
    {'clave': 'deteccion_ac', 'nombre': 'Deteccion de AC'},
    {'clave': 'donacion_voluntaria', 'nombre': 'Donacion Voluntaria'},
    {'clave': 'aferesis_terapeutica', 'nombre': 'Aferesis Terapeutica'},
]


@login_required
@requiere_permiso('estadisticas_pns:panel_pns')
def vista_estadisticas(request):
    """Página standalone (sin panel AdminLTE) para el enlace público del navbar."""
    from .models import ConfiguracionPNS
    config = ConfiguracionPNS.objects.first()
    return render(request, 'estadisticas_pns/vista_estadisticas.html', {
        'hojas': HOJAS_CONFIG,
        'hojas_pendientes': HOJAS_PENDIENTES,
        'config': config,
    })


@login_required
@requiere_permiso('estadisticas_pns:panel_pns')
def hoja_ajax(request):
    from datetime import datetime
    hoja = request.GET.get('hoja', '')
    fi_str = request.GET.get('fi', '')
    ff_str = request.GET.get('ff', '')

    if hoja not in HOJAS_CONFIG:
        return JsonResponse({'error': 'Hoja no valida'}, status=400)

    try:
        fi = datetime.strptime(fi_str, '%Y-%m-%d').date()
        ff = datetime.strptime(ff_str, '%Y-%m-%d').date()
    except Exception:
        return JsonResponse({'error': 'Fechas invalidas. Formato esperado: YYYY-MM-DD'}, status=400)

    if fi > ff:
        return JsonResponse({'error': 'La fecha inicial debe ser menor o igual a la final'}, status=400)

    service_name = HOJAS_CONFIG[hoja]['service']
    from importlib import import_module
    try:
        svc = import_module(f'estadisticas_pns.services.{service_name}')
        resultado = svc.calcular(fi, ff)
    except Exception as e:
        import traceback
        return JsonResponse(
            {'error': f'Error al calcular: {str(e)}', 'detalle': traceback.format_exc()},
            status=500,
        )

    return JsonResponse(resultado, safe=False)


@login_required
@requiere_permiso('estadisticas_pns:panel_pns')
def exportar_excel(request):
    from datetime import datetime
    fi_str = request.GET.get('fi', '')
    ff_str = request.GET.get('ff', '')

    try:
        fi = datetime.strptime(fi_str, '%Y-%m-%d').date()
        ff = datetime.strptime(ff_str, '%Y-%m-%d').date()
    except Exception:
        return HttpResponseBadRequest('Fechas invalidas')

    if fi > ff:
        return HttpResponseBadRequest('La fecha inicial debe ser menor o igual a la final')

    from importlib import import_module
    datos = {}
    errores = []
    for clave, cfg in HOJAS_CONFIG.items():
        try:
            svc = import_module(f'estadisticas_pns.services.{cfg["service"]}')
            datos[clave] = svc.calcular(fi, ff)
        except Exception as e:
            errores.append(f'{clave}: {str(e)}')
            datos[clave] = None

    from .models import ConfiguracionPNS
    config = ConfiguracionPNS.objects.first()

    try:
        from .services.exportador_excel import exportar
        output = exportar(datos, config=config)
    except FileNotFoundError as e:
        return HttpResponseBadRequest(str(e))
    except Exception as e:
        import traceback
        return HttpResponseBadRequest(f'Error generando Excel: {str(e)}')

    nombre = f"PNS_{fi.strftime('%Y%m')}_{ff.strftime('%Y%m')}.xlsx"
    response = HttpResponse(
        output.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="{nombre}"'
    return response


@login_required
def configuracion_pns(request):
    from .models import ConfiguracionPNS
    config = ConfiguracionPNS.objects.first()

    if request.method == 'POST':
        if not config:
            config = ConfiguracionPNS()
        campos = [
            'banco_nombre', 'sector_salud', 'municipio',
            'departamento', 'director', 'responsable_info',
        ]
        for campo in campos:
            setattr(config, campo, request.POST.get(campo, ''))
        config.save()
        messages.success(request, 'Configuracion guardada correctamente.')
        return redirect('estadisticas_pns:configuracion_pns')

    return render(request, 'estadisticas_pns/configuracion.html', {'config': config})

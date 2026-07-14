import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from panel.utils.permisos import requiere_permiso
from base.models import GrupoSanguineo

from .forms import TipoHemocomponenteForm
from .models import (
    HemocomponenteCosto, StockHemocomponente,
    TipoHemocomponente, TipoTarifa, TipoTiempo, Volumen, VarianteHemocomponente,
)


def _sincronizar_stock(producto):
    """Crea filas de StockHemocomponente para cualquier GrupoSanguineo que no tenga aún."""
    existentes = set(
        producto.stocks.values_list('grupo_sanguineo_fk_id', flat=True)
    )
    for grupo in GrupoSanguineo.objects.select_related('id_grupo_abo', 'id_factor_rh').all():
        if grupo.id not in existentes:
            StockHemocomponente.objects.create(
                tipo_hemocomponente_fk=producto,
                grupo_sanguineo_fk=grupo,
            )


# ══════════════════════════════════════════════════════════════════════════════
# LISTADO
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('productos:producto_listar')
def producto_listar(request):
    productos = (
        TipoHemocomponente.objects
        .select_related('tipo_tiempo_fk')
        .order_by('codigo')
    )
    return render(request, 'productos/producto_list.html', {'productos': productos})


# ══════════════════════════════════════════════════════════════════════════════
# CREAR
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('productos:producto_listar')
def producto_crear(request):
    if request.method == 'POST':
        form = TipoHemocomponenteForm(request.POST)
        if form.is_valid():
            producto = form.save()
            _sincronizar_stock(producto)
            messages.success(request, f"Producto '{producto.descripcion or producto.codigo}' creado.")
            return redirect('productos:producto_detalle', pk=producto.pk)
    else:
        form = TipoHemocomponenteForm()
    return render(request, 'productos/producto_form.html', {
        'form': form,
        'titulo': 'Nuevo Producto Hemocomponente',
    })


# ══════════════════════════════════════════════════════════════════════════════
# DETALLE / EDICIÓN
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('productos:producto_listar')
def producto_detalle(request, pk):
    producto = get_object_or_404(
        TipoHemocomponente.objects.select_related('tipo_tiempo_fk'), pk=pk
    )

    if request.method == 'POST':
        form = TipoHemocomponenteForm(request.POST, instance=producto)
        if form.is_valid():
            form.save()
            messages.success(request, 'Producto actualizado correctamente.')
            return redirect('productos:producto_detalle', pk=pk)
    else:
        form = TipoHemocomponenteForm(instance=producto)

    precios = (
        producto.hemocomponentecosto_set
        .select_related('volumen_fk', 'tipo_tarifa_fk')
        .order_by('volumen_fk__cantidad', 'tipo_tarifa_fk__nombre')
    )
    variantes = (
        producto.variantehemocomponente_set
        .order_by('sufijo')
    )

    return render(request, 'productos/producto_detalle.html', {
        'producto': producto,
        'form': form,
        'precios': precios,
        'variantes': variantes,
        'volumenes': Volumen.objects.all().order_by('cantidad'),
        'tarifas': TipoTarifa.objects.all().order_by('nombre'),
    })


# ══════════════════════════════════════════════════════════════════════════════
# ELIMINAR
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('productos:producto_listar')
@require_POST
def producto_eliminar(request, pk):
    producto = get_object_or_404(TipoHemocomponente, pk=pk)
    nombre = producto.descripcion or producto.codigo
    producto.delete()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'ok': True})
    messages.success(request, f"Producto '{nombre}' eliminado.")
    return redirect('productos:producto_listar')


# ══════════════════════════════════════════════════════════════════════════════
# AJAX – Precios (HemocomponenteCosto)
# ══════════════════════════════════════════════════════════════════════════════

# ══════════════════════════════════════════════════════════════════════════════
# AJAX – Variantes (VarianteHemocomponente)
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@require_POST
def variante_agregar(request, pk):
    producto = get_object_or_404(TipoHemocomponente, pk=pk)
    sufijo      = request.POST.get('sufijo', '').strip().upper()
    descripcion = request.POST.get('descripcion', '').strip()
    if not sufijo:
        return JsonResponse({'ok': False, 'error': 'El sufijo es obligatorio.'})
    if len(sufijo) > 3:
        return JsonResponse({'ok': False, 'error': 'El sufijo no puede tener más de 3 caracteres.'})
    if VarianteHemocomponente.objects.filter(tipo_hemocomponente_fk=producto, sufijo=sufijo).exists():
        return JsonResponse({'ok': False, 'error': f'Ya existe la variante "{sufijo}" para este producto.'})
    variante = VarianteHemocomponente.objects.create(
        tipo_hemocomponente_fk=producto,
        sufijo=sufijo,
        descripcion=descripcion or None,
    )
    return JsonResponse({
        'ok': True,
        'id': variante.id,
        'sufijo': variante.sufijo,
        'descripcion': variante.descripcion or '',
        'codigo': str(variante),
    })


@login_required
@require_POST
def variante_editar(request, pk, variante_id):
    variante = get_object_or_404(VarianteHemocomponente, pk=variante_id, tipo_hemocomponente_fk_id=pk)
    sufijo      = request.POST.get('sufijo', '').strip().upper()
    descripcion = request.POST.get('descripcion', '').strip()
    if not sufijo:
        return JsonResponse({'ok': False, 'error': 'El sufijo es obligatorio.'})
    if len(sufijo) > 3:
        return JsonResponse({'ok': False, 'error': 'El sufijo no puede tener más de 3 caracteres.'})
    if (VarianteHemocomponente.objects
            .filter(tipo_hemocomponente_fk_id=pk, sufijo=sufijo)
            .exclude(pk=variante_id)
            .exists()):
        return JsonResponse({'ok': False, 'error': f'Ya existe la variante "{sufijo}" para este producto.'})
    variante.sufijo      = sufijo
    variante.descripcion = descripcion or None
    variante.save()
    return JsonResponse({
        'ok': True,
        'id': variante.id,
        'sufijo': variante.sufijo,
        'descripcion': variante.descripcion or '',
        'codigo': str(variante),
    })


@login_required
@require_POST
def variante_eliminar(request, pk, variante_id):
    variante = get_object_or_404(VarianteHemocomponente, pk=variante_id, tipo_hemocomponente_fk_id=pk)
    variante.delete()
    return JsonResponse({'ok': True})


# ══════════════════════════════════════════════════════════════════════════════
# AJAX – Precios (HemocomponenteCosto)
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@require_POST
def precio_agregar(request, pk):
    producto = get_object_or_404(TipoHemocomponente, pk=pk)
    volumen_id  = request.POST.get('volumen_fk', '').strip()
    tarifa_id   = request.POST.get('tipo_tarifa_fk', '').strip()
    precio_val  = request.POST.get('precio', '').strip()

    if not volumen_id or not tarifa_id or not precio_val:
        return JsonResponse({'ok': False, 'error': 'Complete todos los campos.'})

    try:
        volumen = Volumen.objects.get(pk=volumen_id)
        tarifa  = TipoTarifa.objects.get(pk=tarifa_id)
        costo, created = HemocomponenteCosto.objects.get_or_create(
            tipo_hemocomponente_fk=producto,
            volumen_fk=volumen,
            tipo_tarifa_fk=tarifa,
            defaults={'precio': precio_val},
        )
        if not created:
            costo.precio = precio_val
            costo.save()
        return JsonResponse({
            'ok': True,
            'id': costo.id,
            'volumen': str(volumen),
            'tarifa': str(tarifa),
            'precio': f"{float(costo.precio):.2f}",
        })
    except Exception as e:
        return JsonResponse({'ok': False, 'error': str(e)})


# ══════════════════════════════════════════════════════════════════════════════
# AJAX – Catálogo global: TipoTiempo / Volumen / TipoTarifa
# ══════════════════════════════════════════════════════════════════════════════

@login_required
def tiempo_listar(request):
    items = [{'id': t.id, 'caracteristica': t.caracteristica or '', 'descripcion': t.descripcion or '', 'texto': str(t)}
             for t in TipoTiempo.objects.order_by('caracteristica')]
    return JsonResponse({'ok': True, 'items': items})

@login_required
@require_POST
def tiempo_agregar(request):
    car = request.POST.get('caracteristica', '').strip()
    if not car:
        return JsonResponse({'ok': False, 'error': 'La característica es obligatoria.'})
    t = TipoTiempo.objects.create(
        caracteristica=car,
        descripcion=request.POST.get('descripcion', '').strip() or None,
    )
    return JsonResponse({'ok': True, 'id': t.id, 'caracteristica': t.caracteristica or '',
                         'descripcion': t.descripcion or '', 'texto': str(t)})

@login_required
@require_POST
def tiempo_editar(request, item_id):
    t = get_object_or_404(TipoTiempo, pk=item_id)
    car = request.POST.get('caracteristica', '').strip()
    if not car:
        return JsonResponse({'ok': False, 'error': 'La característica es obligatoria.'})
    t.caracteristica = car
    t.descripcion = request.POST.get('descripcion', '').strip() or None
    t.save()
    return JsonResponse({'ok': True, 'id': t.id, 'caracteristica': t.caracteristica or '',
                         'descripcion': t.descripcion or '', 'texto': str(t)})

@login_required
@require_POST
def tiempo_eliminar(request, item_id):
    t = get_object_or_404(TipoTiempo, pk=item_id)
    if TipoHemocomponente.objects.filter(tipo_tiempo_fk=t).exists():
        return JsonResponse({'ok': False, 'error': 'No se puede eliminar: está en uso por un producto.'})
    t.delete()
    return JsonResponse({'ok': True})


@login_required
def volumen_listar(request):
    items = [{'id': v.id, 'cantidad': v.cantidad, 'unidad': v.unidad, 'texto': str(v)}
             for v in Volumen.objects.order_by('cantidad')]
    return JsonResponse({'ok': True, 'items': items})

@login_required
@require_POST
def volumen_agregar(request):
    try:
        cantidad = int(request.POST.get('cantidad', '').strip())
    except (ValueError, AttributeError):
        return JsonResponse({'ok': False, 'error': 'La cantidad debe ser un número entero.'})
    if cantidad <= 0:
        return JsonResponse({'ok': False, 'error': 'La cantidad debe ser mayor a 0.'})
    unidad = request.POST.get('unidad', 'ml').strip() or 'ml'
    v = Volumen.objects.create(cantidad=cantidad, unidad=unidad)
    return JsonResponse({'ok': True, 'id': v.id, 'cantidad': v.cantidad, 'unidad': v.unidad, 'texto': str(v)})

@login_required
@require_POST
def volumen_editar(request, item_id):
    v = get_object_or_404(Volumen, pk=item_id)
    try:
        cantidad = int(request.POST.get('cantidad', '').strip())
    except (ValueError, AttributeError):
        return JsonResponse({'ok': False, 'error': 'La cantidad debe ser un número entero.'})
    if cantidad <= 0:
        return JsonResponse({'ok': False, 'error': 'La cantidad debe ser mayor a 0.'})
    v.cantidad = cantidad
    v.unidad = request.POST.get('unidad', 'ml').strip() or 'ml'
    v.save()
    return JsonResponse({'ok': True, 'id': v.id, 'cantidad': v.cantidad, 'unidad': v.unidad, 'texto': str(v)})

@login_required
@require_POST
def volumen_eliminar(request, item_id):
    v = get_object_or_404(Volumen, pk=item_id)
    if HemocomponenteCosto.objects.filter(volumen_fk=v).exists():
        return JsonResponse({'ok': False, 'error': 'No se puede eliminar: está en uso en precios de productos.'})
    v.delete()
    return JsonResponse({'ok': True})


@login_required
def tarifa_listar(request):
    items = [{'id': t.id, 'nombre': t.nombre, 'texto': str(t)}
             for t in TipoTarifa.objects.order_by('nombre')]
    return JsonResponse({'ok': True, 'items': items})

@login_required
@require_POST
def tarifa_agregar(request):
    nombre = request.POST.get('nombre', '').strip()
    if not nombre:
        return JsonResponse({'ok': False, 'error': 'El nombre es obligatorio.'})
    if TipoTarifa.objects.filter(nombre__iexact=nombre).exists():
        return JsonResponse({'ok': False, 'error': f'Ya existe el tipo de tarifa "{nombre}".'})
    t = TipoTarifa.objects.create(nombre=nombre)
    return JsonResponse({'ok': True, 'id': t.id, 'nombre': t.nombre, 'texto': str(t)})

@login_required
@require_POST
def tarifa_editar(request, item_id):
    t = get_object_or_404(TipoTarifa, pk=item_id)
    nombre = request.POST.get('nombre', '').strip()
    if not nombre:
        return JsonResponse({'ok': False, 'error': 'El nombre es obligatorio.'})
    if TipoTarifa.objects.filter(nombre__iexact=nombre).exclude(pk=item_id).exists():
        return JsonResponse({'ok': False, 'error': f'Ya existe el tipo de tarifa "{nombre}".'})
    t.nombre = nombre
    t.save()
    return JsonResponse({'ok': True, 'id': t.id, 'nombre': t.nombre, 'texto': str(t)})

@login_required
@require_POST
def tarifa_eliminar(request, item_id):
    t = get_object_or_404(TipoTarifa, pk=item_id)
    if HemocomponenteCosto.objects.filter(tipo_tarifa_fk=t).exists():
        return JsonResponse({'ok': False, 'error': 'No se puede eliminar: está en uso en precios de productos.'})
    t.delete()
    return JsonResponse({'ok': True})


@login_required
@require_POST
def precio_eliminar(request, pk, precio_id):
    costo = get_object_or_404(HemocomponenteCosto, pk=precio_id, tipo_hemocomponente_fk_id=pk)
    costo.delete()
    return JsonResponse({'ok': True})


# ══════════════════════════════════════════════════════════════════════════════
# AJAX – Stock por Grupo Sanguíneo
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@require_POST
def stock_actualizar(request, pk):
    producto = get_object_or_404(TipoHemocomponente, pk=pk)
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({'ok': False, 'error': 'JSON inválido.'})

    for row in data:
        try:
            stock = StockHemocomponente.objects.get(
                pk=row['stock_id'], tipo_hemocomponente_fk=producto
            )
            stock.codigo_libro = (row.get('codigo_libro') or '').strip()
            stock.minimo = int(row.get('minimo') or 0)
            stock.maximo = int(row.get('maximo') or 0)
            stock.save()
        except (StockHemocomponente.DoesNotExist, ValueError, KeyError):
            pass

    return JsonResponse({'ok': True})

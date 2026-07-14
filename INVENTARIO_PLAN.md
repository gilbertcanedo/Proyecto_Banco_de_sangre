# Plan de implementación — Módulo Inventario Completo

## Estado general: COMPLETO ✅

Todo el código fue implementado (services, views, forms, urls, templates, menú).
Este archivo sirve para rastrear el avance de verificación y ajustes sección por sección.

---

## Secciones

| # | Sección | Archivo(s) | Estado |
|---|---------|-----------|--------|
| 1 | `inventario_service.py` | `inventario/services/inventario_service.py` | ✅ Completo |
| 2 | Views nuevas | `inventario/views.py` (líneas 274–683) | ✅ Verificado |
| 3 | Forms | `inventario/forms.py` | ✅ Verificado |
| 4 | URLs | `inventario/urls.py` | ✅ Verificado |
| 5 | Templates (8 nuevos) | `inventario/templates/inventario/` | ✅ Verificado — 1 bug corregido |
| 6 | Menú | `panel/templates/panel/menu/inventario.html` | ✅ Verificado |
| 7 | Verificación `manage.py check` | — | ✅ 0 errores (2 warnings pre-existentes) |
| 8 | Actualizar CLAUDE.md | `CLAUDE.md` | ✅ Ya estaba actualizado — sin cambios |

---

## Detalle por sección

### Sección 1 — inventario_service.py
Funciones implementadas:
- `resolver_tipo_y_objeto(unidad)` — helper polimórfico
- `obtener_stock_por_estado(estado_nombre)`
- `obtener_stock_en_almacen()`
- `obtener_stock_critico(dias=3)`
- `obtener_resumen_por_hemocomponente_y_grupo()`
- `obtener_trazabilidad_unidad(codigo)`
- `ejecutar_resumen_diario()`
- `marcar_vencidas_automaticamente()`

### Sección 2 — Views nuevas
Vistas implementadas (sin tocar las existentes):
- `inventario_dashboard`
- `inventario_ejecutar_resumen`
- `inventario_stock_listar`
- `inventario_vencidas_listar`
- `inventario_marcar_vencidas`
- `inventario_buscar_trazabilidad`
- `inventario_trazabilidad_unidad`
- `inventario_equipos_listar`
- `inventario_equipo_posiciones`
- `inventario_resumen_historico`

### Sección 3 — Forms
- `FiltroStockForm`: estado, tipo_hemocomponente, grupo_sanguineo, vencidas_solo, fecha_desde, fecha_hasta
- `BusquedaTrazabilidadForm`: codigo (autofocus)

### Sección 4 — URLs
Todas las rutas definidas en el prompt están presentes en `inventario/urls.py`.

### Sección 5 — Templates
- `inventario_dashboard.html` — tarjetas + tabla cruzada + alertas vencimiento
- `inventario_stock_list.html` — DataTables + filtros + badges por estado
- `inventario_trazabilidad.html` — línea de tiempo visual con íconos
- `inventario_buscar_trazabilidad.html` — formulario centrado con autofocus
- `inventario_vencidas_list.html` — DataTables + modal marcar vencidas
- `inventario_equipos_list.html` — tabla con barras de progreso
- `inventario_equipo_posiciones.html` — grilla CSS verde/rojo con tooltips
- `inventario_resumen_historico.html` — Chart.js CDN + fallback

### Sección 6 — Menú
Ítems presentes: Dashboard, Stock Actual, Vencidas, Trazabilidad, Equipos, Resumen Histórico, Almacenar Unidad, Listado Almacenamiento.

### Sección 7 — Verificación
- [x] `python manage.py check` → 0 errores, 2 warnings pre-existentes
- [ ] Dashboard carga con inventario vacío (fallback a cálculo en vivo) — verificar en servidor
- [ ] Trazabilidad: código existente → línea de tiempo; código inexistente → mensaje claro
- [ ] Grilla de posiciones: fuente de verdad = Almacenamiento activo
- [ ] Stock listar con filtros funciona
- [ ] Alertas de vencimiento muestran badge correcto

### Sección 8 — CLAUDE.md
- [x] Tabla de apps línea 40: ya incluye dashboard, stock, trazabilidad, equipos, resumen histórico e inventario_service.py
- [x] Dominio línea 104: `obtener_trazabilidad_unidad` ya documentada
- [x] Regla 16 línea 160: `marcar_vencidas_automaticamente` ya existe

---

## Notas técnicas
- `resolver_tipo_y_objeto()` exportado desde `inventario_service.py` e importado en `views.py`
- Chart.js cargado SOLO en `inventario_resumen_historico.html` vía CDN (no en index_master)
- Grilla de posiciones usa `num_columnas = equipo.numero_columnas or 1`
- `marcar_vencidas_automaticamente` usa `filter().update()` — cumple regla 13 de CLAUDE.md

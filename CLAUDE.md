# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

Django 5.2 monolith implementing a blood bank management system ("Banco de Sangre") in Spanish (`LANGUAGE_CODE = 'es'`). It models the full lifecycle of a blood donation: donor registration → collection/triage → lab testing → product creation → inventory/storage → distribution to transfusion units → patient delivery, with parallel rejection/discard tracking.

There is no README; this file and direct code reading are the only docs.

## Commands

A `venv/` (Python 3.13) already exists at the repo root — activate it rather than creating a new one.

```powershell
.\venv\Scripts\Activate.ps1
python manage.py runserver
python manage.py makemigrations <app>
python manage.py migrate
python manage.py createsuperuser
```

**`requirements.txt` is UTF-16 LE encoded**, not UTF-8. A plain `pip install -r requirements.txt` may fail to parse depending on pip/platform; if it errors, re-save the file as UTF-8 first or pass an explicitly re-encoded copy.

There is no test suite — every app's `tests.py` is the unmodified Django stub. Don't assume `python manage.py test` validates anything; verify changes by running the dev server and exercising the relevant view/flow.

Database is SQLite (`db.sqlite3`, checked into the repo) in `proyecto_general/settings.py`. A commented-out PostgreSQL config (`medicina_transfusional` DB) sits right below it — don't uncomment/switch without explicit instruction, since the active schema and data live in the SQLite file. PDF reports use **reportlab** (see `distribucion/views.py::distribucion_pdf`).

## Architecture

### App map (by domain stage)

| App | Domain responsibility | `services/` | UI (urls/views/templates) |
|---|---|---|---|
| `donantes` | Donor registry & lifecycle | yes — `donante_service.py` | yes |
| `procesos` | Donation workflow: questionnaire, triage, citation, collection | yes — `flujo_donacion.py`, `rechazo_service.py` | yes |
| `laboratorio` | Lab testing: immunohematology, immunoserology, screening | yes — `laboratorio_service.py` | yes |
| `produccion` | Turns a donation into blood product bags (`BolsaHija`, padre/hijo barcode logic) | yes — `produccion_service.py` | yes |
| `productos` | Hemocomponent catalog: `TipoHemocomponente`, `Volumen`, `TipoTarifa`, `HemocomponenteCosto` | no | no (reference data via admin) |
| `inventario` | `InventarioUnidad` (stock state machine), `Almacenamiento`/`TipoPosicion` (physical positions), daily summaries. Además: dashboard, stock (listado/filtros), trazabilidad por código, gestión de equipos/posiciones y resumen histórico | yes — `almacenamiento_service.py`, `posicion_service.py`, `inventario_service.py` (stock agregado, trazabilidad, marcar vencidas) | yes (mounted at `/inventario/`) |
| `distribucion` | Distribution of units to transfusion units — **FULLY IMPLEMENTED, use as the reference pattern for any new "salida" module** | yes — `distribucion_service.py` | yes (mounted at `/distribucion/`) |
| `despachos_pacientes` | Patient delivery, reservations — **FULLY IMPLEMENTED** (mirrors `distribucion` pattern). Includes `Hospital`, `TipoPaciente`, `EntregaPaciente`, `EntregaPacienteDetalle`, `EntregaPacienteUnidades`, `AnulacionEntregaPaciente`, `ReservaHemocomponente`, `AnulacionReservaHemocomponente`. Key gotcha: `usuario_registro_fk` on `EntregaPacienteUnidades` is `PersonalResponsable` (no FK to `auth.User`) — the scan screen exposes an explicit select. | yes — `entrega_paciente_service.py` | yes (mounted at `/despachos-pacientes/`) |
| `rechazos` | Rejection/discard tracking (`BajaHemocomponente`, donor rejections) | no | yes |
| `procesamiento` | Pediatric/lavado/STR processing variants (`InventarioPediatrico`, `InventarioLavado`, `InventarioStr`) | no | yes (mounted at `/procesamiento/`) |
| `centros` | Reference data: donation centers, `UnidadTransfusional`, `EquipoAlmacenamiento` | no | yes (mounted at `/centros/`) |
| `configuracion` | Label templates for hemocomponents (`PlantillaEtiquetaHemocomponente` with `logo` ImageField, `BloqueEtiquetaHemocomponente`); editor visual con preview en vivo (`etiqueta_editor`) — JsBarcode se carga desde CDN solo en ese template | no | yes (mounted at `/configuracion/`) |
| `base` | Shared lookup tables (`GrupoSanguineo`, Rh, reagents, lab tests, pathologies, `TipoDocumento`) | no | no |
| `personal` | `PersonalResponsable` staff metadata — **has NO FK to `auth.User`** (see gotchas) | no | no |
| `core` | Public pages + role-redirect dispatcher | no | yes |
| `panel` | Admin dashboard shell (AdminLTE vendored under `panel/static/panel/FrWork/admin_lte`), per-module menu partials in `panel/templates/panel/menu/` | no | yes |
| `agregados` | Login/logged-out templates | no | partial |
| `movimientos` | Dormant/unused (models only, not wired) | no | no |
| `blog`, `pages`, `services` (top-level app), `social` | Unrelated CMS/marketing surface | no | yes |

Note: the `services` **top-level Django app** (CMS showcase at `/services/`) is unrelated to the per-app **`services/` business-logic subfolders**. Don't confuse them.

`base` is the historical successor to a former app named `core` — `core` itself is a *different*, still-active app.

### Auth & role-based routing ("el semáforo")

No custom `User` model. Login redirect: `core.views.vista_redireccion` inspects `request.user.groups` → superuser → `registrar_transfusion`; `Banco_de_Sangre` → `informe_banco_sangre`; `Transfusion` → `registrar_transfusion`; `PNS` → `caratula_PNS`.

**Sistema de permisos dinámicos (implementado 2026-07):** Reemplaza el antiguo `@requiere_grupo` por `@requiere_permiso('app:url_name')` en todas las vistas (168 decoradores migrados). El catálogo de ítems se guarda en `PermisoMenu` (modelo en `personal/models.py`) y la asignación por usuario en `PermisoUsuario`. La caché de sesión (`request.session['permisos_cache']`) evita queries por request; `invalidar_cache_permisos_usuario(user_pk)` la limpia al guardar permisos.

- `panel/utils/permisos.py` — `requiere_permiso`, `get_permisos_usuario`, `invalidar_cache_permisos_usuario`, `usuario_tiene_permiso`. El antiguo `requiere_grupo` sigue presente como wrapper de compatibilidad.
- `personal/templatetags/permisos_tags.py` — `{% tiene_permiso request 'app:url' as var %}` para menús dinámicos.
- `personal/context_processors.py` — expone `permisos_usuario` (set o `None` para superusuario) a todos los templates.
- Todos los `panel/templates/panel/menu/*.html` usan `{% tiene_permiso %}` — el padre se oculta si todos los hijos están ocultos.
- `personal/views.py::personal_asignar_permisos` — UI de asignación de permisos por usuario.

**Para agregar un permiso nuevo:**
1. Agregar la entrada `(codigo, nombre, seccion, icono, orden)` a la lista `PERMISOS` en `personal/management/commands/cargar_permisos_menu.py`.
2. Ejecutar `python manage.py cargar_permisos_menu` (idempotente, 53 ítems base).
3. Decorar la vista con `@requiere_permiso('app:url_name')`.
4. Agregar `{% tiene_permiso request 'app:url_name' as var %}` en el menu partial correspondiente.

El superusuario siempre pasa sin restricción (comprobación explícita en decorator, tag y context processor).

### URL wiring

Root `proyecto_general/urls.py` currently mounts: `core` (at `/`), `panel` (at `/panel/` and also `/transfusiones/`), `services`, `blog`, `pages`, `agregados`, `procesos`, `donantes`, `produccion`, `laboratorio`, `rechazos`, `centros`, `inventario`, `procesamiento`, `configuracion`, `distribucion`, `despachos_pacientes` (at `/despachos-pacientes/`). Still **not** mounted: `productos`, `personal`, `base` (reference data, admin-only).

### Templates & static

Standard `APP_DIRS` convention — each app keeps templates under `templates/<appname>/`. All panel screens extend `panel/index_master.html`; listings extend `panel/layouts/listado.html`; flash messages via `panel/componentes/mensajes.html`. Each module has a sidebar menu partial in `panel/templates/panel/menu/<modulo>.html`, included from `index_master.html`. Treat everything under `vendor/`, `admin_lte/` as third-party — don't hand-edit minified/vendored assets.

### Data flow

```
donantes → procesos (collection/triage) → laboratorio (testing)
  → produccion (BolsaHija) → inventario (InventarioUnidad + Almacenamiento)
  → distribucion (to transfusion units) → despachos_pacientes (to patient)
```
`rechazos` hooks in parallel. `procesamiento` derives pediatric/lavado/STR units from bags.

## Dominio: unidades polimórficas, inventario y almacenamiento

**Estas reglas son la parte más delicada del sistema. Leerlas antes de tocar inventario, distribución, despachos o rechazos.**

### La unidad polimórfica (4 tipos físicos)

Una "unidad" física es exactamente UNO de estos cuatro modelos, referenciados con 4 FKs nullable (patrón repetido en `InventarioUnidad`, `Almacenamiento`, `DistribucionUnidadesEscaneadas`, `EntregaPacienteUnidades`, `ReservaHemocomponente`, `BajaHemocomponente`):

| Tipo | Modelo | Campo de código de barras |
|---|---|---|
| bolsa_hija | `produccion.BolsaHija` | `codigo_hijo` |
| pediatrico | `procesamiento.InventarioPediatrico` | `codigo_barras_pediatrico` |
| lavado | `procesamiento.InventarioLavado` | `codigo_barras_lavado` |
| str | `procesamiento.InventarioStr` | `codigo_barras_str` |

**Asimetría de nombres de campos (fuente frecuente de bugs):** `BolsaHija` usa `tipo_hemocomponente_fk` y `volumen_fk`; los tres modelos de `procesamiento` usan `tipo_hemocomponente` y `volumen` (sin sufijo). Los cuatro usan `id_grupo_sanguineo` para el grupo sanguíneo y `fecha_vencimiento`. Al escribir código genérico, resolver por tipo (ver los helpers de `InventarioUnidad`: `obtener_tipo_hemocomponente()`, `obtener_grupo_sanguineo()`, `obtener_fecha_vencimiento()`).

### InventarioUnidad — máquina de estados

Estados en `inventario.EstadoInventario.nombre_estado` (strings exactos): `EN ALMACEN`, `DISTRIBUIDO`, `ENTREGADO A PACIENTE`, `DADO DE BAJA`, `VENCIDO`, `RECHAZADO`, `CUARENTENA`, `RESERVADO`.

- Toda validación de salida pasa por `InventarioUnidad.validar_disponible_para_salida()` (verifica no vencida + estado EN ALMACEN). Reutilizarla, no reimplementarla.
- **TRAMPA CRÍTICA:** `InventarioUnidad.save()` ejecuta `full_clean()`, y su `clean()` llama `validar_no_usada_en_ningun_proceso()`, que falla si la unidad ya aparece en distribución/entrega/baja activa. Por eso **NUNCA cambiar el estado con `inventario.save()` ni con `cambiar_estado()`** — usar siempre `InventarioUnidad.objects.filter(<fk_unidad>=obj).update(estado_inventario_fk=estado)`, como ya lo hacen todos los `save()` de los modelos de salida.
- Bug conocido (no corregir sin autorización): `esta_activa_en_otro_proceso()` solo revisa `bolsa_hija_fk` y omite pediátrico/lavado/str. El método completo y correcto es `validar_no_usada_en_ningun_proceso()`.
- La trazabilidad completa de una unidad se obtiene con `inventario_service.obtener_trazabilidad_unidad(codigo)` — cruza los 4 tipos polimórficos contra distribución, entregas, bajas y reservas.

### Almacenamiento físico — fuente de verdad

- Regla oficial: una posición está OCUPADA si existe `Almacenamiento` activo (`fecha_liberacion IS NULL`). `TipoPosicion.ocupada` es un flag DERIVADO — nunca usarlo como única fuente.
- **Toda** la lógica de posiciones pasa por `inventario/services/almacenamiento_service.py`, que ya expone (con `tipo` ∈ `"bolsa_hija" | "pediatrico" | "lavado" | "str"`): `obtener_almacenamiento_activo(objeto, tipo)`, `validar_posicion_libre(posicion)`, `validar_unidad_sin_almacenamiento_activo(objeto, tipo)`, `crear_almacenamiento(objeto, tipo, posicion)`, `liberar_almacenamiento(objeto, tipo)`, `sincronizar_posicion(posicion)`, `sincronizar_todas_posiciones()`, `obtener_posiciones_libres(equipo_id)`. **No duplicar estas funciones en services de otras apps.**
- `Almacenamiento.save()` sincroniza `TipoPosicion.ocupada` automáticamente (OCUPADO si hay unidad y no hay `fecha_liberacion`; DISPONIBLE en caso contrario).
- Los modelos de salida (`DistribucionUnidadesEscaneadas`, `EntregaPacienteUnidades`) **NO liberan el almacenamiento** — eso lo hace el service llamando `liberar_almacenamiento(objeto, tipo)` después de crear el escaneo.

### Costos y monedas

- `productos.HemocomponenteCosto` define el precio por (`tipo_hemocomponente_fk`, `volumen_fk`, `tipo_tarifa_fk`). Los precios están en **dólares (USD)**.
- La conversión a bolivianos (Bs) se hace SOLO con el tipo de cambio de la cabecera de la operación (`Distribucion.tipo_cambio`, `EntregaPaciente.tipo_cambio_moneda_oficial`): Bs = precio_USD × tipo_cambio. Los totales en pantalla y PDF se muestran en ambas monedas; los cálculos persistidos se hacen en backend.
- El `save()` de los modelos de escaneo ya busca `HemocomponenteCosto` y asigna `precio_unitario_aplicado`; **no duplicar ese cálculo en services**. Si falta la tarifa en catálogo, el modelo lanza `ValidationError` de catálogo — traducirla a mensaje claro.

### Patrón de módulo de salida (distribución = referencia canónica)

`distribucion` es el patrón a replicar para cualquier flujo de salida (por ejemplo, entrega a paciente):
- Cabecera → grilla de detalles (filas con botón +/−, botón "Producto" por fila) → pantalla de escaneo por detalle (código de barras con autofocus vía AJAX, datos de la unidad, tabla de tarifas con check exclusivo mostrando USD y Bs, sugerencias de unidades compatibles EN ALMACEN, lista de escaneadas con anulación por modal) → "Registrar todo" → listado con DataTables y filtros de fecha → PDF con reportlab.
- El service orquesta con `transaction.atomic()`: validar unidad (existencia, `validar_disponible_para_salida`, coincidencia de hemocomponente/grupo con el detalle, cupo `cantidad_entregada < cantidad_solicitada`) → crear el modelo de escaneo (su `save()` calcula precio y cambia el estado del inventario) → `liberar_almacenamiento(objeto, tipo)` → `actualizar_cantidad_entregada(detalle)`.
- Anulación: crear el modelo de anulación (`AnulacionDistribucion` / `AnulacionEntregaPaciente`) — su `save()` marca `anulado=True` en el escaneo y revierte `InventarioUnidad` a EN ALMACEN — y luego recalcular cantidades/totales. La unidad queda EN ALMACEN **sin posición física**; mostrar: "Unidad devuelta a EN ALMACEN. Requiere nueva ubicación física."
- `cantidad_entregada` se recalcula contando escaneos con `anulado=False`, nunca con incrementos manuales.

### Gotcha: PersonalResponsable y usuarios

`personal.PersonalResponsable` **no tiene FK a `auth.User`** — no hay forma automática de saber qué responsable corresponde al usuario logueado. Campos como `EntregaPacienteUnidades.usuario_registro_fk` (NOT NULL) requieren que la UI pida un select de `PersonalResponsable` explícitamente. No inventar un mapeo por nombre.

## Reglas críticas del proyecto

**Dominio y nomenclatura**
1. El sistema es para BANCO DE SANGRE. No usar el nombre "Medicina Transfusional" en pantallas, reportes o documentación nuevos, salvo que ya exista en código histórico y se solicite explícitamente.
2. El usuario operativo trabaja por código de barras. No debe ingresar IDs internos manualmente.

**Máquina de estados de la donación**
3. `DonacionEtapaControl` es la autoridad para saber si una etapa está HABILITADA, COMPLETADA, BLOQUEADA o RECHAZADA.
4. `procesos/services/flujo_donacion.py` es el punto central de la lógica de avance de etapas.
5. La lógica de negocio debe ir en `services`, no en templates.
6. Las vistas deben coordinar formularios, mensajes, renderizado y redirecciones, pero no contener reglas complejas de negocio si pueden ir a `services`.
7. En modo registro de una etapa, sí se debe validar que la etapa esté HABILITADA.
8. En modo edición de un registro ya creado, no se debe volver a ejecutar la lógica de avance de flujo ni bloquear por etapa COMPLETADA.

**Privacidad y rechazos**
9. En laboratorio y en todos los módulos de inventario/salida (distribución, despachos, reportes PDF), el nombre real del donante debe ocultarse (`***************************` en listados; en salidas mostrar solo códigos).
10. Los rechazos temporales deben cambiar el estado del donante a INACTIVO TEMPORAL.
11. Los rechazos permanentes deben cambiar el estado del donante a BLOQUEADO PERMANENTE.

**Estados base obligatorios**
12. - `EstadoDonante`: ACTIVO, INACTIVO TEMPORAL, BLOQUEADO PERMANENTE.
    - `NivelRechazo`: TEMPORAL, PERMANENTE.
    - `EstadoInventario`: los 8 estados listados en la sección de dominio.
    - Etapas principales: REGISTRO DONACION, CITACION, CODIGO BARRA PADRE, TAMIZAJE PRE-LABORATORIAL, TAMIZAJE CLINICO, EXTRACCION, LABORATORIO INMUNOHEMATOLOGIA, LABORATORIO INMUNOSEROLOGIA, TAMIZAJE SEROLOGICO, RECTIFICACION SANGUINEA, FRACCIONAMIENTO, ALMACENAMIENTO, DISTRIBUCION, ENTREGA A PACIENTE, RECHAZO, FINALIZADO.

**Inventario (resumen operativo)**
13. Cambios de estado de `InventarioUnidad` siempre con `filter().update()`, nunca con `save()`/`cambiar_estado()`.
14. Ocupación de posiciones: fuente de verdad = `Almacenamiento.fecha_liberacion IS NULL`; toda operación vía `inventario/services/almacenamiento_service.py`.
15. No permitir doble salida activa de una unidad (los `UniqueConstraint` condicionales con `anulado=False` ya lo garantizan; los services traducen el error a mensaje claro).
16. Las unidades vencidas deben marcarse con `marcar_vencidas_automaticamente()` antes de cualquier proceso de salida — verificar que `validar_disponible_para_salida()` las rechace aunque no estén marcadas.

**Cambios al esquema y a código histórico**
17. No modificar migraciones antiguas sin autorización explícita.
18. No cambiar nombres de modelos, campos, `db_table`, `ForeignKey` ni `related_name` existentes sin autorización.
19. No tocar archivos vendorizados o minificados como `admin_lte`, `custom.min.js`, `bootstrap`, `jquery`, `select2` o `vendor`.

**Disciplina de cambios**
20. Antes de cambios grandes, primero explicar qué archivos se tocarán y por qué.
21. Para cambios grandes, preferir pasos pequeños y verificables.

**Estilo visual y UI compartida**
22. Mantener el estilo visual basado en `panel/index_master.html` y `panel/layouts/listado.html`.
23. Los listados deben seguir el patrón usado: filtros por fecha cuando corresponda, DataTables, botón editar, botón imprimir/PDF si aplica, modales para anulación con motivo.
24. Los mensajes deben usar el sistema existente: `panel/componentes/mensajes.html`.
25. Cada módulo nuevo agrega su menú en `panel/templates/panel/menu/<modulo>.html` (patrón de `distribucion.html`: `<li>` con ícono FontAwesome + `nav child_menu`) y su `{% include %}` en `index_master.html`.
26. Los PDF se generan con reportlab siguiendo el patrón de `distribucion_pdf`.
27. **Responsive (implementado 2026-07-04, ver `FASE0_PLAN_RESPONSIVE.md` para el detalle completo por archivo):** el panel es responsive desde 360px hasta escritorio, sin alterar la apariencia de escritorio (>=992px). Estrategia: scroll horizontal (`table-responsive`) en vez del plugin DataTables Responsive (nunca vendorizado; no reintroducir sus CDN). Reglas a seguir en módulos nuevos o al tocar templates existentes:
    - Toda tabla va envuelta en `<div class="table-responsive">` (ya lo hereda `panel/layouts/listado.html`; en pantallas fuera de ese layout hay que agregarlo a mano).
    - Los grupos de botones de acción (guardar/cancelar, volver/registrar, etc.) van en un contenedor con clase `banco-actions` (fuera de un `<form>`) o `banco-form-actions` (dentro de un `<form>`) — banco.css los pone a ancho completo y apilados solo en `@media (max-width: 576px)`. **Nunca** usar `.btn { width:100% }` suelto en un `<style>` de template: rompe los botones `btn-sm`/`btn-xs` de las filas de tabla (bug ya corregido en varios archivos; no reintroducirlo).
    - Todo `col-md-*`/`col-lg-*` debe llevar su `col-sm-*` (normalmente `col-sm-12`, o `col-sm-6` para pares de campos numéricos cortos) para apilar en móvil.
    - Cajas de formulario centradas en escritorio usan la clase `.form-box-centrado` (no repetir `max-width` a mano en el `<style>` del template).
    - No usar `col-xs-*` ni `col-md-offset-*` (sintaxis Bootstrap 3, no válida en Bootstrap 4 de este proyecto).

**Patrones técnicos establecidos**
28. **Edición de registros con `clean()` validante:** nunca llamar `instance.save()` directamente en vistas de edición cuando el modelo tiene un `clean()` que revalida la etapa. Usar siempre `.objects.filter(pk=...).update(campo=valor, ...)`. Patrón aplicado en: `LaboratorioInmunohematologia`, `LaboratorioInmunoserologia`, `TamizajeSerologico`, `BolsaHija`. Si el form es un `ModelForm`, leer `form.cleaned_data` y pasar los valores al `update()`.
29. **Reversión de rechazos de donante:** nunca borrar `RechazoDonante` — siempre marcar `anulado=True` vía `AnulacionRechazoDonante` (su `save()` lo hace automáticamente). Reactivar el donante a ACTIVO solo si no tiene otro `RechazoDonante` activo (`anulado=False`). Función centralizada: `revertir_rechazo_y_aceptar_etapa(donacion, nombre_etapa, motivo_anulacion)` en `flujo_donacion.py`.
30. **`BolsaHija.clean()` acepta FRACCIONAMIENTO en HABILITADA o COMPLETADA:** decisión explícita para permitir agregar bolsas a una `Produccion` ya finalizada (edición). No revertir esto sin autorización.
31. **Rechazo de hemocomponente es independiente del rechazo de donante:** usar `BajaHemocomponente` + `EstadoInventario("RECHAZADO")` para dar de baja una bolsa. Este flujo nunca toca `Donante.estado_donante_fk` ni `DonacionEtapaControl`. El rechazo del donante solo se crea mediante `rechazar_donacion()` desde el flujo de etapas.
32. **Código hijo:** `codigo_hijo = codigo_padre[:13] + variante.sufijo`. Siempre calculado en servidor (`produccion_service.generar_codigo_hijo`). El endpoint `fraccionamiento_verificar_codigo_hijo` permite preview AJAX + verificación de unicidad en DB. En edición, recalcular `codigo_hijo` si cambia la variante, excluyendo la bolsa misma del chequeo de unicidad.
33. **Módulos de laboratorio y producción cerrados (implementados en sesión 2026-07):** Laboratorio Inmunohematología, Laboratorio Inmunoserología, Tamizaje Serológico, Rectificación de Grupo Sanguíneo, Producción/Fraccionamiento (4 fases: formulario visual, generación de códigos, persistencia transaccional, edición completa + PDF + impresión de códigos). No reimplementar ni duplicar la lógica ya existente en sus `services/`.
34. **`simple_history` instalado para auditoría:** `BajaHemocomponente` (y potencialmente otros modelos) usan `HistoricalRecords()`. Al instalar `simple_history` en un entorno nuevo o al agregar `HistoricalRecords` a un modelo, ejecutar `python manage.py migrate` para crear las tablas históricas.
35. **Formularios principales usan layout de cards premium con gradiente, tipografía Inter y micro-animaciones (patrón FORMS PRO en `panel/static/panel/css/banco.css`, sección `/* === FORMS PRO === */`).** Clases principales: `.fp-card` (gradiente superior rojo, sombra en capas, hover elevación), `.fp-icon-chip` + `.fp-card-header-text` (chip circular + título + subtítulo), `.fp-label` (uppercase 600), `.fp-action-bar`, `.fp-donante-banner` (con `.fp-avatar` e iniciales), `.fp-btn-primary` / `.fp-btn-ghost` / `.fp-btn-generate` / `.fp-btn-add`. Inter se importa vía `<link>` en cada template. Aplicado en `donante_form.html`, `donacion_form.html` y `codigo_barra_padre_form.html`. El registro de donante redirige al formulario de donación con el donante preseleccionado (`?donante_id=<pk>`). Al agregar un formulario principal nuevo, aplicar este mismo patrón.
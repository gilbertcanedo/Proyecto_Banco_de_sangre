# FASE 0 — Auditoría y Plan Responsive

## Decisión de estrategia para tablas

**Estrategia elegida: `table-responsive` (scroll horizontal) uniforme.**

Razones:
- `panel/layouts/listado.html` ya envuelve toda tabla en `div.table-responsive` → los 29 listados del Grupo A están cubiertos de serie.
- El plugin DataTables Responsive se carga vía CDN en cada template individual, pero NUNCA se vendorizó localmente: esas clases `dt-responsive nowrap` en las tablas no hacen nada hoy (sin servidor CDN o con red caída).
- Mezclar el plugin de colapso de columnas con `table-responsive` de scroll es inconsistente; el prompt aprueba explícitamente la alternativa de scroll.
- Funciona para los tres tipos de tabla del proyecto: DataTables, estáticas, chevron-expand.
- Sin nueva dependencia JS que vendorizar.

**Acción global en Fase 1:**
- Quitar la carga CDN del plugin Responsive (`dataTables.responsive.min.js` / `responsive.bootstrap4.min.css`) de cada template que la tenga.
- Quitar la clase `dt-responsive` de los `<table>` (no hace nada; no confundir con el atributo HTML `dt-responsive` del plugin).
- La clase `nowrap` en tablas se preserva vía regla CSS en banco.css: `table.nowrap th, table.nowrap td { white-space: nowrap; }`.

---

## Problema crítico en banco.css actual (corregir en Fase 1 antes que todo)

```css
/* ACTUAL — ROTO: aplica a TODOS los botones incluyendo los de filas de tabla */
@media (max-width: 768px) {
  .btn { width: 100%; margin-bottom: 8px; }
}
```

Esto rompe los `btn-xs` / `btn-sm` dentro de celdas `<td>`. Se cambia a:

```css
/* CORRECCIÓN */
@media (max-width: 576px) {
  .banco-actions .btn,
  .banco-form-actions .btn { width: 100%; margin-bottom: 8px; }
}
```

Se agrega la clase `banco-form-actions` al div de botones de formularios.

---

## GRUPO A — 29 listados que extienden `panel/layouts/listado.html` ✔ COMPLETO (verificado 2026-07-04)

Verificado por grep en todo el repo: 0 coincidencias de `dataTables.responsive`, `responsive.bootstrap4`,
`dt-responsive` o `responsive: true` en cualquier `*_list.html`. Los 3 casos chevron ya tienen
`div.table-responsive` en la tabla interna. `rechazo_donante_list.html` y los `@media` restantes en
`tamizaje_pre_list`, `tamizaje_clinico_list`, `extraccion_list`, `fraccionamiento_list` son `@media print`
(no duplican banco.css) — se conservan.

Heredan `table-responsive` del layout. El scroll en mobile ya funciona.

**Trabajo común a todos:**
1. Quitar CDN DataTables Responsive (JS + CSS) de los templates que lo cargan.
2. Quitar clase `dt-responsive` del `<table>`.
3. Los filtros de fecha ya usan Bootstrap inline — en mobile apilan solos con la regla de banco.css.
4. El botón "Nuevo/Crear" en `.banco-actions` quedará `width:100%` en mobile gracias a la corrección de banco.css.

**Sub-casos especiales:**

| Template | Particularidad |
|---|---|
| `procesamiento/pediatrico_list.html` | Chevron-expand: tabla interna ya dentro de `div > table` sin wrapper; agregar `div.table-responsive` alrededor de `.tabla-fracciones`. |
| `procesamiento/str_list.html` | Idem chevron-expand: agregar `div.table-responsive` en fila detalle. |
| `produccion/fraccionamiento_list.html` | Idem chevron-expand: agregar `div.table-responsive` en `.tabla-bolsas-det`. |
| `procesamiento/lavado_list.html` | Usa DataTables; quitar plugin CDN; el `div.table-responsive` ya viene del layout. |
| `rechazos/rechazo_donante_list.html` | Tiene `@media` propio para botones — consolidar en banco.css; quitar del template. |

**Listado completo Grupo A:**
1. `donantes/donante_list.html`
2. `procesos/donacion_list.html`
3. `procesos/citacion_list.html`
4. `procesos/tamizaje_pre_list.html`
5. `procesos/tamizaje_clinico_list.html`
6. `procesos/extraccion_list.html`
7. `laboratorio/inmunohematologia_list.html`
8. `laboratorio/inmunoserologia_list.html`
9. `laboratorio/tamizaje_serologico_list.html`
10. `laboratorio/rectificacion_grupo_list.html`
11. `produccion/codigo_barra_padre_list.html`
12. `produccion/fraccionamiento_list.html` ⚠ chevron
13. `procesamiento/pediatrico_list.html` ⚠ chevron
14. `procesamiento/str_list.html` ⚠ chevron
15. `procesamiento/lavado_list.html`
16. `inventario/almacenamiento_list.html`
17. `distribucion/distribucion_list.html`
18. `despachos_pacientes/entrega_paciente_list.html`
19. `despachos_pacientes/reserva_list.html`
20. `despachos_pacientes/tipo_paciente_list.html`
21. `despachos_pacientes/hospital_list.html`
22. `rechazos/rechazo_donante_list.html` ⚠ @media propio
23. `rechazos/posible_rechazo_list.html`
24. `rechazos/baja_list.html`
25. `rechazos/motivo_baja_list.html`
26. `centros/equipo_almacenamiento_list.html`
27. `configuracion/etiqueta_config_list.html`
28. `configuracion/etiqueta_bloques_list.html`
29. `configuracion/anticoagulante_list.html`

---

## GRUPO B — Pantallas complejas que NO extienden listado.html

### B1 — Pantallas de ESCANEO (Prioridad 1 — uso frecuente en tablet) ✔ COMPLETO (verificado 2026-07-04)

| Template | Problemas encontrados | Plan | Estado |
|---|---|---|---|
| `distribucion/distribucion_escaneo.html` | Tarifa labels: `display:inline-block`; tabla de unidades escaneadas sin wrapper; alert de info fija en una línea | Input a `w-100`; tarifa labels con `flex-wrap:wrap`; tabla escaneadas en `div.table-responsive`; alert apilable | ✔ table-responsive y col-sm-12 ya existían; tarifa labels (`inline-block` + `margin-bottom`) ya envuelven sin flexbox; ✔ agregado `banco-actions` a botones inferiores |
| `inventario/almacenamiento_panel.html` | Input + botón en `col-md-4` / `col-md-2` sin clase `col-sm-*`; tabla de posiciones sin wrapper | Input `col-12 col-md-4`; tabla posiciones en `div.table-responsive` | ✔ ya tenía `col-sm-12`; no existe tabla de posiciones en este template (es un select) — nada que envolver |
| `rechazos/baja_panel.html` | Ya diseñado responsive-first en esta sesión | Verificar únicamente | ✔ verificado, sin cambios |
| `despachos_pacientes/entrega_paciente_escaneo.html` | Misma estructura que distribucion_escaneo | Mismas correcciones | ✔ ídem distribucion_escaneo |

### B2 — Pantallas de DETALLE con grilla de filas (Prioridad 2)

| Template | Problemas | Plan | Estado |
|---|---|---|---|
| `distribucion/distribucion_detalle.html` | Tabla de detalles con `dt-responsive nowrap` sin wrapper; cabecera usa `col-md-*` bien | Envolver tabla en `div.table-responsive`; quitar `dt-responsive`; totales y btn "Registrar" a ancho completo en mobile | ✔ table-responsive ya existía; ✔ agregado `banco-form-actions`/`banco-actions` a botones (2026-07-04) |
| `despachos_pacientes/entrega_paciente_detalle.html` | Misma estructura | Idem | ✔ ídem (2026-07-04) |
| `produccion/fraccionamiento_detalle.html` | Tabla sin wrapper | Envolver en `div.table-responsive` | ✔ table-responsive ya existía; ✔ agregado `banco-actions` a botones inferiores (2026-07-04) |
| `produccion/fraccionamiento_editar.html` | Tabla editable con muchas columnas; **tenía el bug crítico `@media{.btn{width:100%}}` global duplicado** (rompía los botones `btn-sm` de la tabla de bolsas) | `div.table-responsive` + scroll; NO apilar columnas editables | ✔ table-responsive ya existía; ✔ quitado el `@media .btn` global roto; ✔ agregado `banco-actions` a botones inferiores (2026-07-04) |
| `produccion/fraccionamiento_form.html` | Idem | Idem | ✔ ídem: quitado `@media .btn` global roto; ✔ `banco-actions`/`banco-form-actions` agregados a los dos grupos de botones (2026-07-04) |
| `laboratorio/inmunohematologia_detalles.html` | Tablas de reactivos sin wrapper; **mismo bug crítico `@media{.btn{width:100%}}` global** | `div.table-responsive` | ✔ table-responsive ya existía; ✔ quitado el `@media .btn` global roto; ✔ `banco-actions` en botones inferiores (2026-07-04) |
| `laboratorio/inmunohematologia_detalle_edit.html` | Idem + inline widths + mismo bug `@media .btn` | Idem + quitar widths fijos | ✔ quitado `@media .btn` global roto; ✔ `banco-form-actions` en botones (2026-07-04). Los `col-md-6` ya usan `col-sm-12`, sin widths inline pendientes |
| `laboratorio/inmunoserologia_detalle.html` | Tablas sin wrapper | `div.table-responsive` | ✔ table-responsive ya existía; ✔ `banco-actions` agregado (2026-07-04) |
| `laboratorio/tamizaje_serologico_detalle.html` | Idem | Idem | ✔ ídem (2026-07-04) |

### B3 — Formularios (Prioridad 3)

**Problema común:** cajas con `max-width: 900px` o `max-width: 700px` sin media query → en mobile quedan bien pero el intent era centrarlas en desktop; cambiar a regla condicional:

```css
/* banco.css */
.form-box-centrado { width: 100%; }
@media (min-width: 992px) {
  .form-box-centrado { max-width: 900px; margin: 0 auto; }
}
```

Y agregar clase `form-box-centrado` al contenedor en cada formulario.

**Plan general para todos los formularios:**
- Botones Guardar/Cancelar: agregar clase `banco-form-actions` al div contenedor.
- Verificar que los `col-md-*` no tengan anchos inline que anulen el apilado Bootstrap.
- `<select>` y `<input>` ya tienen `form-control` → apilan bien.
- `@media` propios duplicados de banco.css → eliminar del template.

| Template | Problema específico | Estado |
|---|---|---|
| `rechazos/rechazo_donante_form.html` | `.rechazo-box { max-width:900px }` + `@media .btn { width:100% }` duplicado | ✔ quitado el `@media .btn` roto (se preservó el resto del `@media` para `.rechazo-title`); botón "+" del input-group ya no se ve forzado a 100%; Grabar/Cancelar ahora en `.banco-form-actions` (mantienen ancho completo en móvil). `.rechazo-box` (max-width:900px sin condicional) se deja igual — no rompe nada, es cosmético/desktop, fuera del alcance de este pase (2026-07-04) |
| `rechazos/posible_rechazo_form.html` | Mismo bug `@media .btn` (no listado originalmente en el plan, encontrado por grep) | ✔ quitado; Guardar/Volver envueltos en `.banco-form-actions` (2026-07-04) |
| `laboratorio/inmunohematologia_form.html` | Tabla de reactivos inline con `nowrap`; inputs sin col-sm; **mismo bug `@media .btn`** | ✔ ya no tiene inline widths ni tabla de reactivos (los campos usan `col-md-4/6 col-sm-12`, sin nowrap); ✔ quitado `@media .btn` roto; ✔ Confirmar/Volver en `.banco-form-actions` (2026-07-04) |
| `laboratorio/inmunoserologia_form.html` | Ídem + `nowrap` en table; **mismo bug `@media .btn`** | ✔ tabla de patologías ya en `table-responsive`; el botón "Retirar" (btn-sm dentro de la tabla) ya no se fuerza a 100% tras quitar el bug; ✔ Volver/Guardar en `.banco-form-actions` (2026-07-04) |
| `laboratorio/tamizaje_serologico_form.html` | `@media` propio (mismo bug `.btn`) | ✔ quitado; Volver/Guardar/Rechazo en `.banco-form-actions` (2026-07-04) |
| `procesos/extraccion_form.html` | `@media` propio (mismo bug `.btn`) | ✔ quitado; botones en `.banco-form-actions` (2026-07-04) |
| `procesos/tamizaje_pre_form.html` | `@media` propio (mismo bug `.btn`) | ✔ quitado (se conservó la regla de `.info-item`); botones en `.banco-form-actions` (2026-07-04) |
| `procesos/tamizaje_clinico_form.html` | `@media` propio (mismo bug `.btn`) | ✔ ídem tamizaje_pre_form (2026-07-04) |
| `produccion/codigo_barra_padre_form.html` | Mismo bug `@media .btn` (no listado originalmente, encontrado por grep) | ✔ quitado; botón "Generar" del input-group ya no se ve forzado a 100%; Registrar/Volver en `.banco-form-actions`; Generar Vista/Imprimir en `.banco-actions` (2026-07-04) |
| `despachos_pacientes/hospital_form.html` | Verificar col-md stacking | ✔ ya bien (`col-md-7 col-sm-12`); nota fuera de alcance: usa `col-md-offset-2` (sintaxis BS3, no aplica en BS4) — no se tocó porque cambiaría el layout de escritorio actual |
| `despachos_pacientes/tipo_paciente_form.html` | Verificar col-md stacking | ✔ ídem hospital_form |
| `despachos_pacientes/entrega_paciente_form.html` | Verificar col-md stacking | ✔ ya bien (`col-sm-6`/`col-sm-12` en todos los campos) |
| `distribucion/distribucion_form.html` | Verificar col-md stacking | ✔ ya bien (`col-sm-6`/`col-sm-12` en todos los campos) |
| `centros/equipo_almacenamiento_form.html` | Verificar col-md stacking | ✔ **corregido** — 6 `col-md-6` no tenían ningún `col-sm-*` (único caso real encontrado en este barrido); agregado `col-sm-12` (2026-07-04) |
| `configuracion/anticoagulante_form.html` | Verificar col-md stacking | ✔ ya bien (sin columnas internas) |
| `configuracion/etiqueta_config_form.html` | Verificar col-md stacking | ✔ **corregido** — 11 `col-md-{2,3,4,6}` sin `col-sm-*`; agregado `col-sm-12` a todos (2026-07-04) |
| `configuracion/etiqueta_bloque_form.html` | Verificar col-md stacking | ✔ **corregido** — 15 `col-md-{2,3,4,6}` sin `col-sm-*`; agregado `col-sm-12` a los campos anchos y `col-sm-6` a los numéricos pequeños (X/Y/Ancho/Alto mm, Activo, Orden, etc.) para que se emparejen 2 por fila en móvil en vez de ir uno por uno (2026-07-04) |
| Listados de `hospital`, `tipo_paciente`, `equipo_almacenamiento`, `etiqueta_config`, `etiqueta_bloques`, `anticoagulante` | — | ✔ ya cubiertos por el barrido de Grupo A (extienden `listado.html`) |

### B4 — Paneles / Dashboards (Prioridad 4) ✔ COMPLETO (verificado 2026-07-04, sin cambios necesarios)

**Problema común:** tiles `x_panel` dentro de `col-md-4` sin `col-sm-12`. Ya algunos tienen `col-sm-12`, otros no.

**Resultado de la verificación:** los 15 archivos ya usan `col-sm-12` en todos sus `col-md-*`/`col-lg-*` (patrón consistente en todo el módulo, aparentemente ya construido responsive-first). No se encontró ningún caso de columnas sin fallback — **cero cambios requeridos**.

| Template | Nota |
|---|---|
| `distribucion/distribucion_panel.html` | ✔ Tiles `col-md-4 col-sm-12` ya bien |
| `procesos/donacion_dashboard.html` | ✔ `col-md-5 col-sm-12` y `col-md-7 col-sm-12` ya bien (el plan original lo marcaba pendiente; ya estaba resuelto) |
| `procesos/extraccion_panel.html` | ✔ `col-md-8/4 col-sm-12` ya bien |
| `procesos/tamizaje_clinico_panel.html` | ✔ ya bien |
| `procesos/tamizaje_pre_panel.html` | ✔ ya bien |
| `laboratorio/inmunohematologia_panel.html` | ✔ ya bien |
| `laboratorio/inmunoserologia_panel.html` | ✔ ya bien |
| `laboratorio/tamizaje_serologico_panel.html` | ✔ ya bien |
| `laboratorio/rectificacion_grupo_panel.html` | ✔ ya bien (tabla ya en `table-responsive`) |
| `despachos_pacientes/entrega_paciente_panel.html` | ✔ `col-md-4 col-sm-12` en los 3 tiles, tabla ya responsive |
| `despachos_pacientes/reserva_panel.html` | ✔ `col-md-5/7 col-sm-12`, tabla ya responsive |
| `produccion/fraccionamiento_panel.html` | ✔ ya bien |
| `procesamiento/pediatrico_panel.html` | ✔ `col-md-6/3 col-sm-12`, tabla ya responsive |
| `procesamiento/lavado_panel.html` | ✔ ídem |
| `procesamiento/str_panel.html` | ✔ `col-md-* col-sm-12` en todos los campos del formulario; nota menor fuera de alcance: usa `col-xs-9`/`col-xs-3` (sintaxis Bootstrap 3, no reconocida en BS4) en el par input+botón de búsqueda GR/PFC — no se tocó porque ya así se ve igual hoy en escritorio y corregirlo cambiaría el layout actual (violaría la regla de "escritorio idéntico") |

### B5 — Pantallas de impresión / códigos de barra (NO TOCAR)

Estas pantallas son documentos de impresión, no uso interactivo:
- `procesamiento/str_codigo_barra.html`
- `procesamiento/lavado_codigo_barra.html`
- `procesamiento/pediatrico_codigo_barra.html`
- `procesamiento/pediatrico_etiquetas_multiples.html`
- `produccion/codigo_barra_padre_reimprimir.html`
- `produccion/fraccionamiento_imprimir_codigos.html`

---

## GRUPO C — Templates con anchos fijos / @media duplicados

Subset de A y B con issues puntuales:

| Template | Issue | Fix |
|---|---|---|
| `banco.css` | `.btn { width:100% }` en `@media` es global → rompe botones en tablas | Acotar a `.banco-actions .btn` y `.banco-form-actions .btn` |
| `rechazos/rechazo_donante_form.html` | `max-width: 900px` absoluto + `@media .btn` duplicado | Usar `.form-box-centrado`; quitar `@media` del template |
| `laboratorio/inmunohematologia_form.html` | `style="width:40%"` inline en inputs | Quitar; usar `col-md-*` |
| `laboratorio/inmunoserologia_form.html` | Ídem | Ídem |
| `procesos/extraccion_form.html` | `@media` propio que duplica banco.css | Eliminar |
| `procesos/tamizaje_pre_form.html` | `@media` propio | Eliminar |
| `procesos/tamizaje_clinico_form.html` | `@media` propio | Eliminar |
| `laboratorio/tamizaje_serologico_form.html` | `@media` propio + anchos fijos | Limpiar |
| `produccion/fraccionamiento_list.html` | `@media` propio para `.no-print` | Conservar (específico de impresión) |
| `produccion/fraccionamiento_detalle.html` | `@media` propio para `.no-print` | Conservar |

---

## GRUPO D — Pantallas fuera del panel (NO TOCAR en este sprint)

CMS/marketing (`blog`, `pages`, `services`, `core/home`, `agregados`): no forman parte del panel operativo. Solo `agregados/login.html` podría beneficiarse pero no es prioridad.

---

## Resumen de cambios en banco.css

Nueva sección `/* === RESPONSIVE === */` al final con:

1. Corrección `.btn` scope → `.banco-actions .btn` y `.banco-form-actions .btn`.
2. `.form-box-centrado` con max-width condicional.
3. `table.nowrap th, table.nowrap td { white-space: nowrap }` (preserva comportamiento sin plugin).
4. Inputs, selects y botones: `min-height: 44px` en `@media (max-width: 768px)` para toque. ✔ agregado (2026-07-04), excluyendo `btn-sm`/`btn-xs` para no romper tablas densas
5. `.modal-dialog { margin: 0.5rem }` en mobile para modales no cortados.
6. `div.x_content .table-responsive { -webkit-overflow-scrolling: touch }` para scroll suave.
7. `.banco-actions { display: flex; flex-wrap: wrap; gap: 8px }` para botones de acción.

---

## Orden de ejecución propuesto

| Fase | Trabajo | # archivos |
|---|---|---|
| **Fase 1** | banco.css + listado.html + index_master.html (Responsive strategy) | 3 |
| **Fase 2** | 29 listados Grupo A | 29 |
| **Fase 3 — B1** | 4 pantallas de escaneo | 4 |
| **Fase 3 — B2** | 9 pantallas de detalle | 9 |
| **Fase 3 — B3** | ~24 formularios | 24 |
| **Fase 3 — B4** | ~15 paneles/dashboards | 15 |
| **Total estimado** | | ~84 archivos |

---

*Escrito el 2026-07-04 — pendiente de confirmación antes de iniciar Fase 1.*

---

## Cierre — 2026-07-04

**Completo:** Fase 1 (incl. `min-height:44px` táctil), Grupo A (29/29), B1 (4/4), B2 (9/9), B3 completo (9 con el bug crítico + barrido final de 8 formularios sueltos — 2 correcciones reales: `equipo_almacenamiento_form.html` y los dos formularios de `configuracion/etiqueta_*`), B4 (15/15, verificación sin cambios necesarios). B5 confirmado no tocar. Regla de "escritorio idéntico a hoy" respetada en todo momento — los `@media` agregados/tocados solo afectan `<=768px`/`<=576px`.

**Verificación realizada:** `python manage.py check` limpio (solo warnings preexistentes no relacionados); cada archivo tocado compiló con `get_template()` y quedó con `<div>` balanceados; el servidor de desarrollo arranca y sirve `200` sin errores. **No se pudo hacer verificación visual real en navegador a 360/768/1366px** — no hay herramienta de navegador/screenshot disponible en este entorno; la validación en esos anchos fue por razonamiento estático del CSS (breakpoints de banco.css + clases aplicadas), no por render real. Recomendado: abrir manualmente `distribucion_escaneo`, `distribucion_detalle` y `distribucion_panel` (u homólogos) con DevTools en 360/768/1366px antes de dar por cerrado el sprint.

**CLAUDE.md actualizado** con la regla 26 (Responsive) documentando las convenciones (`table-responsive`, `banco-actions`/`banco-form-actions`, `form-box-centrado`, `col-sm-*` obligatorio, prohibición de `col-xs-*`/`col-md-offset-*`/`.btn{width:100%}` suelto) para que los módulos futuros las sigan sin releer este plan completo.

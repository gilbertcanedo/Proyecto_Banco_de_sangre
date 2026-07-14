# ESTADISTICAS_PNS — Plan de implementación

## Estado: FASE 1 COMPLETA (2026-07-11)

---

## ✅ Completado

### Infraestructura
- [x] `es_intramural = BooleanField(default=False)` en `centros/models.py` + migración aplicada
- [x] App `estadisticas_pns` creada y registrada en `INSTALLED_APPS`
- [x] Migración `0001_initial.py` de `ConfiguracionPNS` aplicada
- [x] URL montada en `/estadisticas-pns/` con namespace `estadisticas_pns`
- [x] 2 permisos registrados en BD vía `cargar_permisos_menu`
- [x] Menú en `panel/templates/panel/menu/estadisticas_pns.html`
- [x] Include en `index_master.html` línea 83

### Services implementados
- [x] `calculo_base.py` — constantes, helpers de fechas, `meses_en_rango`, `grupo_edad`
- [x] `mapeo_pns.py` — mapeo motivo_baja→PNS, tipo_donacion→PNS, tipo_unidad→dist, grupo_sanguineo→PNS
- [x] `produccion_distribucion.py` — BolsaHija + InventarioPediatrico/Lavado/Str, distribución por tipo unidad, descartes por mes
- [x] `grupo_sanguineo.py` — conteo por grupo sanguíneo PNS (O+/B+/AB+…) por mes y hemo
- [x] `descarte.py` — BajaHemocomponente por 7 causas PNS
- [x] `uso_hemocomponentes.py` — EntregaPacienteUnidades por hospital por mes
- [x] `tamizaje_serologico.py` — LaboratorioInmunoserologiaDetalle reactivos por grupo_edad, tipo_donación, patología, M/F
- [x] `tipificacion.py` — Donaciones por grupo sanguíneo confirmado, edad, sexo
- [x] `tamizaje_clinico.py` + thin wrappers `_intra.py` / `_extra.py` (filtrado por `es_intramural`)
- [x] `total_extraccion.py` — extracciones por mes, edad, sexo, tipo, intramural/extramural
- [x] `exportador_excel.py` — lee plantilla con `keep_vba=True`, escribe Produccion + Grupo Sanguineo + Descarte

### Vistas
- [x] `panel_pns` — pantalla principal con selector de hojas
- [x] `hoja_ajax` — endpoint AJAX GET → JSON con datos por hoja
- [x] `exportar_excel` — descarga .xlsm con datos calculados
- [x] `configuracion_pns` — CRUD datos del banco (nombre, director, etc.)

### Templates
- [x] `panel.html` — FP-card style, selector de 9 hojas activas + 8 pendientes (disabled), AJAX rendering con renderers JS por tipo
- [x] `configuracion.html` — formulario de configuración

---

## 🔲 Pendiente (Fase 2)

### Excel export — hojas complejas (requieren cell-mapping exacto)
- [ ] Escribir hoja USO DE HEMOCOMPONENTES (hospital × hemo × M/F — necesita mapeo fila por UnidadTransfusional)
- [ ] Escribir hoja TAMIZAJE SEROLOGICO (age groups × pathologies × tipo_donacion)
- [ ] Escribir hoja TIPIFICACIÓN DE DONANTES
- [ ] Escribir hoja TAMIZAJE CLINICO INTRA/EXTRA
- [ ] Escribir hoja TOTAL DE EXTRACCIÓN
- [ ] Escribir hoja DATOS GRAL. (cabecera con ConfiguracionPNS)

### Hojas no implementadas aún (botones disabled en UI)
- [ ] Tamizaje Clínico Aféresis
- [ ] Quimioluminiscencia
- [ ] Irradiado y Filtrados
- [ ] Autoexclusión
- [ ] Reacciones Adversas
- [ ] Detección de AC
- [ ] Donación Voluntaria
- [ ] Aféresis Terapéutica

### Mejoras UX
- [ ] Caché por (hoja, fi, ff) con TTL 5 min (LocMemCache)
- [ ] Columna M/F en Uso de Hemocomponentes si se agrega sexo_paciente a EntregaPaciente
- [ ] Paginación de tabla USO (70 hospitales × meses = tabla grande)

---

## Archivos clave

| Archivo | Propósito |
|---|---|
| `estadisticas_pns/views.py` | 4 vistas, `HOJAS_CONFIG` dict |
| `estadisticas_pns/services/calculo_base.py` | Constantes y helpers |
| `estadisticas_pns/services/mapeo_pns.py` | Keyword mappers |
| `estadisticas_pns/services/exportador_excel.py` | Genera .xlsm desde plantilla |
| `estadisticas_pns/templates/estadisticas_pns/panel.html` | UI principal |
| `centros/models.py` | Campo `es_intramural` (nuevo) |
| `personal/management/commands/cargar_permisos_menu.py` | 2 entradas PNS agregadas |

## Reglas de negocio críticas
- Edad calculada siempre desde `Donacion.fecha - Donante.fecha_nacimiento` (nunca `Donante.edad`)
- Grupos de edad: 18-25, 26-30, 31-40, 41-50, 51-60, 61-65; sin dato → "Sin dato"
- Codigos hemo PNS: ST, PG, PFC, PC, CRIO, CP, CPAF, GRL (+ PED variants)
- Causas de descarte: 7 categorías PNS (Serología Reactiva, Caducidad, Hemólisis, Lipemia, Ruptura de Bolsa, Extracción Insuficiente, Otras)

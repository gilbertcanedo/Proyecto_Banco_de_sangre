# Plan de implementación — Sistema de Permisos Dinámicos por Ítem de Menú

## Estado general: COMPLETO (2026-07-05)

Reemplaza `@requiere_grupo` por `@requiere_permiso('app:url_name')` con catálogo de
ítems de menú en BD y asignación por usuario. Superusuario siempre pasa sin restricción.

---

## Partes

| # | Sección | Archivos | Estado |
|---|---------|----------|--------|
| 1 | Modelos `PermisoMenu` + `PermisoUsuario` + migración | `personal/models.py`, migración 0005 | ✅ Completo |
| 2 | Management command `cargar_permisos_menu` | `personal/management/commands/` | ✅ Completo (53 ítems, idempotente) |
| 3 | Decorador `requiere_permiso` + helper + caché | `panel/utils/permisos.py` | ✅ Completo |
| 4 | Aplicar `@requiere_permiso` en todas las vistas | Todas las apps | ✅ Completo (168 decoradores migrados en 12 apps) |
| 5 | Vista `personal_asignar_permisos` + template | `personal/views.py`, `personal_asignar_permisos.html` | ✅ Completo |
| 6 | Template tag `tiene_permiso` + menús dinámicos | `personal/templatetags/`, todos los `menu/*.html` | ✅ Completo (14 menús) |
| 7 | Context processor `permisos_usuario` | `personal/context_processors.py`, `settings.py` | ✅ Completo |
| 8 | Actualizar CLAUDE.md + documentación de flujo | `CLAUDE.md` | ✅ Completo |

---

## Restricciones críticas

- NO tocar modelos de inventario, distribución, despachos, laboratorio, producción
- NO cambiar `db_table` de PersonalResponsable ni campos existentes
- Mantener `requiere_grupo` funcionando (wrapper del nuevo sistema)
- Superusuario siempre pasa sin restricción
- Responsive: todo template nuevo sigue FASE0_PLAN_RESPONSIVE.md
- Mostrar migración Parte 1 antes de aplicar (regla del usuario)

---

## Decisiones de diseño

- Caché de permisos en `request.session['permisos_cache']` — invalidar al guardar permisos
- `cargar_permisos_menu` es idempotente (usa `get_or_create`)
- URLs no existentes en catálogo → `activo=False` automáticamente
- Template tag `tiene_permiso` lee de sesión para evitar queries por request
- Menú padre se oculta si TODOS sus hijos están ocultos (variable acumuladora en template)

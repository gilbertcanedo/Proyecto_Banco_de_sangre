# Plan de implementación — Usuarios / Roles / Login / Auditoría / Índices

## Estado general: EN PROGRESO

---

## Secciones

| Parte | Sección | Archivos | Estado |
|---|---------|----------|--------|
| 1.1 | `PersonalResponsable.usuario_fk` + migraciones | `personal/models.py`, `0002_*` | ✅ Ya existía |
| 1.2 | Pre-cargar PersonalResponsable en pantallas de escaneo | `distribucion/views.py`, `despachos_pacientes/views.py`, `rechazos/views.py`, templates | ✅ Ya existía (solo aplica a entrega_paciente_escaneo) |
| 2.1 | Decoradores `requiere_grupo` / `requiere_superusuario` | `panel/utils/permisos.py` | ✅ Ya existía |
| 2.2 | Aplicar decoradores a todas las vistas | Múltiples apps | ✅ Completado — ver detalle |
| 3.1 | Migración de grupos (10 grupos) | `personal/migrations/0003_*`, `0004_*` | ✅ Aplicada |
| 3.2 | CRUD de Personal + pantallas de roles | `personal/views.py`, `personal/templates/` | ✅ Ya existía |
| 3.3 | Menú Personal en panel | `panel/templates/panel/menu/personal.html` | ✅ Ya existía (verificar) |
| 4.1 | Login mejorado (bloqueo 5 intentos, 15 min) | `agregados/views.py`, `login.html` | ✅ Implementado |
| 4.2 | Password change templates | `panel/templates/panel/password_change*.html` | ✅ Ya existía |
| 4.3 | Dropdown de usuario en index_master | `panel/templates/panel/index_master.html` | ✅ Implementado |
| 5   | Índices DB en modelos | `inventario`, `distribucion`, `despachos_pacientes`, `procesamiento`, `produccion`, `procesos` | ✅ Aplicados (migraciones 0001–0010) |
| 6   | `simple_history` + auditoría (`HistoricalRecords`) | 9 modelos auditados | ✅ Aplicado |

---

## Detalle por sección

### Parte 1.2 — Pre-cargar PersonalResponsable en escaneos
Si `request.user.personal_responsable` existe, pasar como contexto a:
- `distribucion/views.py::distribucion_escaneo` → `distribucion_escaneo.html`
- `despachos_pacientes/views.py::entrega_paciente_escaneo` → `entrega_paciente_escaneo.html`
- `rechazos/views.py::baja_panel` → `baja_panel.html`

### Parte 4.1 — Login mejorado
- Custom `LoginConBloqueo` subclasifica `LoginView` en `agregados/views.py`
- Usa `django.core.cache`: clave `"login_fail_{username}"`, TTL 900 s
- Umbral: 5 intentos → bloqueo 15 min con mensaje claro en template
- Template `login.html`: mostrar intentos restantes / mensaje de bloqueo

### Parte 4.3 — Dropdown usuario (COMPLETADO)
Cambios en `panel/templates/panel/index_master.html`:
- Nombre completo (`first_name + last_name`, o `username`)
- Cargo e iniciales de `personal_responsable` si existe
- Enlace "Mi perfil" → `personal:personal_mi_perfil`
- Enlace "Cambiar contraseña" → `password_change`
- "Cerrar sesión" ya existía

---

## Notas técnicas
- `requiere_grupo` y `requiere_superusuario` ya implementados en `panel/utils/permisos.py`
- NO romper el semáforo de `core/views.py` — los 10 grupos son ADICIONALES
- PersonalResponsable NO tiene FK a `auth.User` de forma automática; `usuario_fk` es OneToOne nullable
- En templates: `request.user.personal_responsable` devuelve `""` (string vacío) si no existe el related object → usar `{% if %}`

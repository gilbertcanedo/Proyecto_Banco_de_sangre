# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

Django 5.2 monolith implementing a blood bank management system ("Banco de Sangre") in Spanish (`LANGUAGE_CODE = 'es'`). It models the full lifecycle of a blood donation: donor registration → collection/triage → lab testing → product creation → inventory → distribution → patient delivery, with parallel rejection/discard tracking.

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

There is no test suite — every app's `tests.py` is the unmodified Django stub (3 lines, no test cases). Don't assume `python manage.py test` validates anything; verify changes by running the dev server and exercising the relevant view/flow.

Database is SQLite (`db.sqlite3`, checked into the repo) in `proyecto_general/settings.py`. A commented-out PostgreSQL config (`medicina_transfusional` DB) sits right below it — don't uncomment/switch without explicit instruction, since the active schema and data live in the SQLite file.

## Architecture

### App map (by domain stage)

| App | Domain responsibility | Has `services/` business-logic module? |
|---|---|---|
| `donantes` | Donor registry & lifecycle | yes — `donante_service.py` (e.g. `generar_codigo_donante`) |
| `procesos` | Donation workflow: questionnaire, triage, citation, collection | yes — `flujo_donacion.py`, `rechazo_service.py` |
| `laboratorio` | Lab testing: immunohematology, immunoserology, screening | yes — `laboratorio_service.py` |
| `produccion` | Turns a donation into blood product bags (hijas/padre barcode logic) | yes — `produccion_service.py` |
| `productos` | Hemocomponent type/catalog reference data | no |
| `inventario` | Stock of product units, storage positions, daily summaries | no |
| `distribucion` | Distribution of units to transfusion units | no |
| `despachos_pacientes` | Patient transfusion orders & fulfillment, reservations | no |
| `rechazos` | Rejection/discard tracking (donor and product) | no |
| `procesamiento` | Pediatric and advanced processing variants | no |
| `centros` | Reference data: donation centers, transfusion units, equipment | no |
| `base` | Shared reference/lookup tables (blood groups, Rh factor, reagents, lab tests, pathologies, etc.) consumed by `procesos`/`laboratorio` | no |
| `personal` | Staff metadata (`PersonalResponsable`) | no |
| `core` | Public pages (home/about/store) + the role-redirect dispatcher (see below) | no |
| `panel` | Admin dashboard shell, themed with the bundled AdminLTE static assets (`panel/static/panel/FrWork/admin_lte`) | no |
| `agregados` | Holds the login/logged-out templates used by the root-level auth views; its own `urls.py` is mostly commented out | no |
| `movimientos` | Inventory movement types/concepts models exist but the app has no migrations beyond `__init__` and isn't wired into root `urls.py` — effectively dormant/unused | no |
| `blog`, `pages`, `services` (top-level app), `social` | Unrelated CMS/marketing surface (posts, static pages, services showcase, social links) — separate from the blood-bank domain apps above | no |

Note: the `services` **top-level Django app** (CMS "services showcase", routed at `/services/`) is unrelated to the per-app **`services/` business-logic subfolders** (`donantes/services/`, `procesos/services/`, `laboratorio/services/`, `produccion/services/`) — same name, different purpose. Don't confuse them.

`base` is the historical successor to a former app named `core` — `core` itself is a *different*, still-active app (public pages + role redirect), per the comment in `settings.py`:
```python
'base',           # ← Este es el nuevo nombre (antes "core")
```

### Auth & role-based routing ("el semáforo")

There's no custom `User` model — authorization is plain Django `Groups`: `Banco_de_Sangre`, `Transfusion`, `PNS`. Login goes through the default `django.contrib.auth` views (templates supplied by `agregados/`).

After login, `core.views.vista_redireccion` (registered both at `/dashboard/` in the root `urls.py` and again at `panel/redireccionar/` as `vista_redireccion` — two URL names pointing at logically the same dispatch idea) inspects `request.user.groups` and redirects:
- superuser → `registrar_transfusion`
- `Banco_de_Sangre` → `informe_banco_sangre`
- `Transfusion` → `registrar_transfusion`
- `PNS` → `caratula_PNS`
- no matching group → renders the login template again

`panel/views.py` duplicates similar group-check helpers (`es_banco`, `es_transfusion`, `es_pns`). When adding a new role-gated view, follow this existing group-membership pattern (`user.groups.filter(name=...).exists()` or `user.is_superuser`) rather than introducing a new permissions scheme.

### URL wiring

Root `proyecto_general/urls.py` only mounts apps that have user-facing routes: `core` (at `/`), `panel`, `services`, `blog`, `pages` (at `/page/`), `agregados`, `procesos`, `donantes`, `produccion`, `laboratorio`, `rechazos`. Apps like `inventario`, `distribucion`, `despachos_pacientes`, `procesamiento`, `productos`, `centros`, `personal`, `base` are in `INSTALLED_APPS` (for models/migrations/admin) but have no app-level `urls.py` mounted at the project level — they're consumed internally (via the `services/` business-logic modules and direct model imports) rather than exposing their own views.

### Templates & static

Standard Django `APP_DIRS` convention — each app keeps templates under `templates/<appname>/`. `panel` carries its own large vendored AdminLTE/Bootstrap/jQuery static tree under `panel/static/panel/FrWork/admin_lte`; `core` vendors Bootstrap/jQuery/Font Awesome separately under `core/static/core/vendor`. Treat everything under `vendor/`, `admin_lte/`, `node_modules`-style trees as third-party — don't hand-edit minified/vendored assets.

### Data flow

```
donantes (donor) → procesos (collection/triage) → laboratorio (testing)
  → produccion (bag/product creation) → inventario (stock)
  → distribucion (to transfusion units) → despachos_pacientes (to patient)
```
`rechazos` hooks into this chain in parallel to record donor/product rejections at any stage. `procesamiento` provides pediatric-specific variants of the inventory/processing steps.

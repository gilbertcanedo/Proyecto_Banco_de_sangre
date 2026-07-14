"""
Management command para cargar (o actualizar) el catálogo de ítems de menú
en la tabla PermisoMenu. Es IDEMPOTENTE: se puede ejecutar N veces sin
crear duplicados ni borrar permisos asignados a usuarios.

Flujo para agregar un nuevo ítem al menú en el futuro:
  1. Agregar el <li> con {% tiene_permiso 'app:url_name' %} en el template
     correspondiente de panel/templates/panel/menu/<modulo>.html.
  2. Agregar la tupla en la lista PERMISOS de este archivo.
  3. Ejecutar:  python manage.py cargar_permisos_menu
  4. El nuevo ítem aparece en la pantalla de asignación de permisos.
  5. El admin asigna el permiso a los usuarios que corresponda.
  ¡Sin tocar el código de permisos ni hacer migraciones!
"""
from django.core.management.base import BaseCommand
from django.urls import reverse, NoReverseMatch

from personal.models import PermisoMenu

# Catálogo completo: (codigo, nombre_display, seccion, icono, orden)
PERMISOS = [
    # Donaciones
    ('procesos:donacion_crear',          'Registrar Donación',             'Donaciones',         'fa-tint',                1),
    ('procesos:donacion_listar',         'Listado de Donaciones',          'Donaciones',         'fa-list',                2),
    ('procesos:citacion_listar',         'Citaciones',                     'Donaciones',         'fa-calendar',            3),

    # Donantes
    ('donantes:donante_crear',           'Registrar Donante',              'Donantes',           'fa-user-plus',           1),
    ('donantes:donante_listar',          'Listado de Donantes',            'Donantes',           'fa-users',               2),

    # Producción
    ('produccion:codigo_barra_padre_listar', 'Centro Código Barra Padre', 'Producción',         'fa-barcode',             1),

    # Tamizajes
    ('procesos:tamizaje_pre_panel',      'Pre-Laboratorial',               'Tamizajes',          'fa-flask',               1),
    ('procesos:tamizaje_clinico_panel',  'Tamizaje Clínico',               'Tamizajes',          'fa-stethoscope',         2),

    # Extracción
    ('procesos:extraccion_panel',        'Registrar Extracción',           'Extracción',         'fa-medkit',              1),
    ('procesos:extraccion_registrados',  'Historial Extracción',           'Extracción',         'fa-history',             2),

    # Fraccionamiento
    ('produccion:fraccionamiento_panel',    'Fraccionamiento',             'Fraccionamiento',    'fa-tint',                1),
    ('produccion:fraccionamiento_listar',   'Listado Producción',          'Fraccionamiento',    'fa-list',                2),
    ('procesamiento:pediatrico_panel',      'Fraccionamiento Pediátrico',  'Fraccionamiento',    'fa-child',               3),
    ('procesamiento:pediatrico_listar',     'Listado Pediátrico',          'Fraccionamiento',    'fa-list-alt',            4),
    ('procesamiento:lavado_panel',          'Lavado de Hemocomponente',    'Fraccionamiento',    'fa-tint',                5),
    ('procesamiento:lavado_listar',         'Listado de Lavados',          'Fraccionamiento',    'fa-list-alt',            6),
    ('procesamiento:str_panel',             'Sangre Total Reconstituida',  'Fraccionamiento',    'fa-tint',                7),
    ('procesamiento:str_listar',            'Listado STR',                 'Fraccionamiento',    'fa-list-alt',            8),
    ('procesamiento:almacenamiento_panel',  'En Espera de Ubicación',      'Almacenamiento',     'fa-inbox',               1),
    ('procesamiento:almacenamiento_listar', 'Listado de Almacenamiento',   'Almacenamiento',     'fa-list',                2),

    # Laboratorio
    ('laboratorio:inmunohematologia_panel',    'Inmunohematología',              'Laboratorio', 'fa-flask',   1),
    ('laboratorio:inmunoserologia_panel',      'Inmunoserología',                'Laboratorio', 'fa-flask',   2),
    ('laboratorio:inmunohematologia_listar',   'Listado Inmunohematología',      'Laboratorio', 'fa-list',    3),
    ('laboratorio:inmunoserologia_listar',     'Listado Inmunoserología',        'Laboratorio', 'fa-list',    4),
    ('laboratorio:tamizaje_serologico_panel',  'Tamizaje Serológico',            'Laboratorio', 'fa-vial',    5),
    ('laboratorio:tamizaje_serologico_listar', 'Listado Tamizaje Serológico',    'Laboratorio', 'fa-list',    6),
    ('laboratorio:rectificacion_grupo_panel',  'Rectificación Grupo Sanguíneo',  'Laboratorio', 'fa-check',   7),
    ('laboratorio:rectificacion_grupo_listar', 'Listado Rectificaciones',        'Laboratorio', 'fa-list',    8),

    # Rechazos
    ('rechazos:rechazo_donante_listar',  'Rechazos de Donantes',           'Rechazos',           'fa-times-circle',        1),
    ('rechazos:posible_rechazo_listar',  'Posibles Rechazos',              'Rechazos',           'fa-exclamation-triangle', 2),
    ('rechazos:baja_panel',              'Dar de Baja Unidad',             'Rechazos',           'fa-ban',                 3),
    ('rechazos:baja_listar',             'Listado de Bajas',               'Rechazos',           'fa-list',                4),
    ('rechazos:motivo_baja_listar',      'Motivos de Baja',                'Rechazos',           'fa-cog',                 5),

    # Equipos de Almacenamiento
    ('centros:equipo_almacenamiento_crear',  'Registrar Equipo',           'Equipos de Alm.',    'fa-plus',                1),
    ('centros:equipo_almacenamiento_listar', 'Listado de Equipos',         'Equipos de Alm.',    'fa-list',                2),

    # Inventario
    ('inventario:almacenamiento_panel',           'Almacenar Unidad',          'Inventario', 'fa-cubes',       1),
    ('inventario:almacenamiento_listar',          'Listado Almacenamiento',    'Inventario', 'fa-list',        2),
    ('inventario:inventario_dashboard',           'Dashboard Inventario',      'Inventario', 'fa-tachometer',  3),
    ('inventario:inventario_stock_listar',        'Stock Actual',              'Inventario', 'fa-boxes',       4),
    ('inventario:inventario_vencidas_listar',     'Unidades Vencidas',         'Inventario', 'fa-exclamation', 5),
    ('inventario:inventario_buscar_trazabilidad', 'Trazabilidad por Código',   'Inventario', 'fa-search',      6),
    ('inventario:inventario_equipos_listar',      'Equipos de Almacenamiento', 'Inventario', 'fa-archive',     7),
    ('inventario:inventario_resumen_historico',   'Resumen Histórico',         'Inventario', 'fa-chart-line',  8),

    # Configuración Etiquetas
    ('configuracion:etiqueta_config_listar', 'Plantillas de Etiqueta',     'Config. Etiquetas',  'fa-tag',                 1),
    ('configuracion:anticoagulante_listar',  'Tipos de Anticoagulante',    'Config. Etiquetas',  'fa-flask',               2),

    # Distribución
    ('distribucion:distribucion_crear',  'Nueva Distribución',             'Distribución',       'fa-plus',                1),
    ('distribucion:distribucion_listar', 'Listado de Distribuciones',      'Distribución',       'fa-list',                2),

    # Entrega a Paciente
    ('despachos_pacientes:entrega_paciente_panel',  'Nueva Entrega a Paciente', 'Entrega a Paciente', 'fa-hospital', 1),
    ('despachos_pacientes:entrega_paciente_listar', 'Listado de Entregas',      'Entrega a Paciente', 'fa-list',     2),
    ('despachos_pacientes:hospital_listar',         'Hospitales',               'Entrega a Paciente', 'fa-building', 3),
    ('despachos_pacientes:tipo_paciente_listar',    'Tipos de Paciente',        'Entrega a Paciente', 'fa-user',     4),
    ('despachos_pacientes:reserva_listar',          'Reservas',                 'Entrega a Paciente', 'fa-bookmark', 5),

    # Portal Transfusional — gestión de usuarios (panel interno)
    ('centros:portal_usuarios_listar', 'Usuarios Portal Transfusional',   'Portal Transfusional', 'fa-hospital-o',          1),

    # Personal (solo visible para admin — la vista ya tiene requiere_superusuario/Banco_de_Sangre)
    ('personal:personal_listar',     'Personal Responsable',               'Personal',           'fa-id-card',             1),
    ('personal:grupo_listar',        'Gestión de Roles',                   'Personal',           'fa-shield',              2),
    ('personal:personal_auditoria',  'Auditoría',                          'Personal',           'fa-history',             3),

    # Productos Hemocomponentes
    ('productos:producto_listar',    'Listado de Productos',               'Productos',          'fa-flask',               1),
    ('productos:producto_crear',     'Nuevo Producto',                     'Productos',          'fa-plus',                2),

    # Estadisticas PNS
    ('estadisticas_pns:panel_pns',         'Formulario PNS',         'Estadisticas PNS',  'fa-bar-chart',  1),
    ('estadisticas_pns:configuracion_pns', 'Configuracion PNS',      'Estadisticas PNS',  'fa-cog',        2),
]


class Command(BaseCommand):
    help = (
        "Carga o actualiza el catálogo de ítems de menú en PermisoMenu. "
        "Es idempotente: se puede ejecutar múltiples veces sin efectos secundarios."
    )

    def handle(self, *args, **options):
        creados = 0
        actualizados = 0

        for codigo, nombre_display, seccion, icono, orden in PERMISOS:
            # Verificar si la URL existe en la configuración actual
            try:
                reverse(codigo)
                activo = True
            except NoReverseMatch:
                activo = False
                self.stdout.write(
                    self.style.WARNING(f"  URL no encontrada (activo=False): {codigo}")
                )

            permiso, created = PermisoMenu.objects.get_or_create(
                codigo=codigo,
                defaults={
                    'nombre_display': nombre_display,
                    'seccion': seccion,
                    'icono': icono,
                    'orden': orden,
                    'activo': activo,
                }
            )

            if created:
                creados += 1
                self.stdout.write(f"  + Creado: {permiso}")
            else:
                # Actualizar campos descriptivos por si cambiaron, pero no tocar activo
                # (el admin puede haberlo desactivado manualmente)
                changed = False
                for campo, valor in [
                    ('nombre_display', nombre_display),
                    ('seccion', seccion),
                    ('icono', icono),
                    ('orden', orden),
                ]:
                    if getattr(permiso, campo) != valor:
                        setattr(permiso, campo, valor)
                        changed = True
                if changed:
                    permiso.save(update_fields=['nombre_display', 'seccion', 'icono', 'orden'])
                    actualizados += 1
                    self.stdout.write(f"  ~ Actualizado: {permiso}")

        self.stdout.write(self.style.SUCCESS(
            f"\nListo — {creados} creados, {actualizados} actualizados, "
            f"{len(PERMISOS) - creados - actualizados} sin cambios."
        ))
        self.stdout.write(
            "\nFlujo para agregar un nuevo permiso en el futuro:\n"
            "  1. Agregar {% tiene_permiso 'app:url_name' %} en el template del menú.\n"
            "  2. Agregar la tupla en PERMISOS de este archivo.\n"
            "  3. Ejecutar: python manage.py cargar_permisos_menu\n"
            "  4. Asignar el permiso al usuario desde /personal/<pk>/permisos/\n"
        )

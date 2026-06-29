from django.contrib import admin
from .models import ProcesoPediatrico, InventarioPediatrico, InventarioStr, InventarioLavado

# ========================================================
# CONFIGURACIÓN EN LÍNEA (INLINE) PARA PEDIÁTRICO
# ========================================================
class InventarioPediatricoInline(admin.StackedInline): # 🌟 Cambiado a StackedInline para que quepan todos los campos verticalmente
    """
    Permite registrar las alícuotas pediátricas con TODOS sus campos
    directamente desde la pantalla del Proceso Clínico (cabecera).
    """
    model = InventarioPediatrico
    extra = 1
    
    # 🎯 TODOS los campos del modelo están expuestos aquí en grupos visuales limpios:
    fieldsets = (
        ('Datos Básicos de la Alícuota', {
            'fields': (('codigo_barras_pediatrico', 'estado'),)
        }),
        ('Especificaciones Clínicas', {
            'fields': (('tipo_hemocomponente', 'id_grupo_sanguineo'), ('volumen', 'variante_hemocomponente'))
        }),
        ('Información de Control (Trazabilidad)', {
            'fields': (('donante', 'codigo_donante'), ('lote', 'tubuladura'))
        }),
        ('Tiempos y Control Cronológico', {
            'fields': (('fecha_fraccionamiento', 'hora_fraccionamiento'), ('fecha_vencimiento', 'hora_vencimiento'))
        }),
    )
    
    # Buscadores rápidos dentro del inline para relaciones
    autocomplete_fields = ['tipo_hemocomponente', 'id_grupo_sanguineo', 'volumen', 'variante_hemocomponente']


# ========================================================
# ADMIN: PROCESO PEDIÁTRICO (CABECERA)
# ========================================================
@admin.register(ProcesoPediatrico)
class ProcesoPediatricoAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_codigo_madre', 'fecha_proceso', 'usuario_responsable')
    list_display_links = ('id', 'get_codigo_madre')
    list_filter = ('fecha_proceso', 'usuario_responsable')
    search_fields = ('bolsa_madre_origen__codigo_hijo',)
    
    autocomplete_fields = ['bolsa_madre_origen', 'usuario_responsable']
    inlines = [InventarioPediatricoInline]

    @admin.display(description='Bolsa Madre Origen')
    def get_codigo_madre(self, obj):
        if obj.bolsa_madre_origen:
            return obj.bolsa_madre_origen.codigo_hijo
        return "Sin asignar"


# ========================================================
# ADMIN: INVENTARIO PEDIÁTRICO (VISTA INDEPENDIENTE)
# ========================================================
@admin.register(InventarioPediatrico)
class InventarioPediatricoAdmin(admin.ModelAdmin):
    list_display = (
        'codigo_barras_pediatrico', 'get_codigo_madre', 'tipo_hemocomponente', 
        'id_grupo_sanguineo', 'volumen', 'fecha_vencimiento', 'estado'
    )
    list_display_links = ('codigo_barras_pediatrico',)
    list_filter = ('estado', 'tipo_hemocomponente', 'id_grupo_sanguineo', 'fecha_vencimiento')
    
    search_fields = (
        'codigo_barras_pediatrico', 
        'proceso_pediatrico__bolsa_madre_origen__codigo_hijo',
        'donante', 'codigo_donante'
    )
    
    autocomplete_fields = ['proceso_pediatrico', 'tipo_hemocomponente', 'id_grupo_sanguineo', 'volumen', 'variante_hemocomponente']
    
    fieldsets = (
        ('Identificación Única', {
            'fields': ('proceso_pediatrico', 'codigo_barras_pediatrico', 'estado')
        }),
        ('Datos Clínicos y Trazabilidad', {
            'fields': ('tipo_hemocomponente', 'id_grupo_sanguineo', 'volumen', 'variante_hemocomponente')
        }),
        ('Información de Control (Donante/Lote)', {
            'fields': ('donante', 'codigo_donante', 'lote', 'tubuladura')
        }),
        ('Fechas y Vencimientos', {
            'fields': (('fecha_fraccionamiento', 'hora_fraccionamiento'), ('fecha_vencimiento', 'hora_vencimiento'))
        }),
    )

    @admin.display(description='Código Madre')
    def get_codigo_madre(self, obj):
        if obj.proceso_pediatrico and obj.proceso_pediatrico.bolsa_madre_origen:
            return obj.proceso_pediatrico.bolsa_madre_origen.codigo_hijo
        return "Sin Proceso"


# ========================================================
# ADMIN: INVENTARIO STR (SANGRE TOTAL RECONSTITUIDA)
# ========================================================
@admin.register(InventarioStr)
class InventarioStrAdmin(admin.ModelAdmin):
    list_display = (
        'codigo_barras_str', 'get_bolsa_globulos', 'get_bolsa_plasma', 
        'tipo_hemocomponente', 'id_grupo_sanguineo', 'fecha_vencimiento', 'estado'
    )
    list_display_links = ('codigo_barras_str',)
    list_filter = ('estado', 'id_grupo_sanguineo', 'fecha_vencimiento')
    
    search_fields = (
        'codigo_barras_str', 
        'bolsa_globulos__codigo_hijo', 
        'bolsa_plasma__codigo_hijo',
        'donante', 'codigo_donante'
    )
    
    autocomplete_fields = ['bolsa_globulos', 'bolsa_plasma', 'tipo_hemocomponente', 'id_grupo_sanguineo', 'volumen', 'variante_hemocomponente']

    fieldsets = (
        ('Producto Terminado STR', {
            'fields': ('codigo_barras_str', 'estado')
        }),
        ('Bolsas de Origen (Insumos)', {
            'fields': ('bolsa_globulos', 'bolsa_plasma')
        }),
        ('Especificaciones Clínicas', {
            'fields': ('tipo_hemocomponente', 'id_grupo_sanguineo', 'volumen', 'variante_hemocomponente')
        }),
        ('Datos del Donante / Lote', {
            'fields': ('donante', 'codigo_donante', 'lote', 'tubuladura')
        }),
        ('Registro Cronológico', {
            # 🌟 CORREGIDO: Agregamos 'hora_vencimiento' al lado de 'fecha_vencimiento'
            'fields': (
                ('fecha_reconstitucion', 'hora_reconstitucion'), 
                ('fecha_vencimiento', 'hora_vencimiento')
            )
        }),
    )

    @admin.display(description='Padre Glóbulos')
    def get_bolsa_globulos(self, obj):
        return obj.bolsa_globulos.codigo_hijo if obj.bolsa_globulos else "N/A"

    @admin.display(description='Padre Plasma')
    def get_bolsa_plasma(self, obj):
        return obj.bolsa_plasma.codigo_hijo if obj.bolsa_plasma else "N/A"


# ========================================================
# ADMIN: INVENTARIO LAVADO
# ========================================================
@admin.register(InventarioLavado)
class InventarioLavadoAdmin(admin.ModelAdmin):
    list_display = (
        'codigo_barras_lavado', 'get_bolsa_origen', 'tipo_hemocomponente', 
        'id_grupo_sanguineo', 'volumen', 'fecha_vencimiento', 'estado'
    )
    list_display_links = ('codigo_barras_lavado',)
    list_filter = ('estado', 'tipo_hemocomponente', 'fecha_vencimiento')
    
    search_fields = (
        'codigo_barras_lavado', 
        'bolsa_origen__codigo_hijo',
        'donante', 'codigo_donante'
    )
    
    autocomplete_fields = ['bolsa_origen', 'tipo_hemocomponente', 'id_grupo_sanguineo', 'volumen', 'variante_hemocomponente']

    fieldsets = (
        ('Identificación del Lavado', {
            'fields': ('codigo_barras_lavado', 'bolsa_origen', 'estado')
        }),
        ('Atributos de Calidad', {
            'fields': ('tipo_hemocomponente', 'id_grupo_sanguineo', 'volumen', 'variante_hemocomponente')
        }),
        ('Datos de Production', {
            'fields': ('donante', 'codigo_donante', 'lote', 'tubuladura')
        }),
        ('Control de Caducidad (Crítico 24h)', {
            'fields': ('fecha_lavado', 'fecha_vencimiento', 'hora_vencimiento')
        }),
    )

    @admin.display(description='Bolsa Origen')
    def get_bolsa_origen(self, obj):
        return obj.bolsa_origen.codigo_hijo if obj.bolsa_origen else "N/A"
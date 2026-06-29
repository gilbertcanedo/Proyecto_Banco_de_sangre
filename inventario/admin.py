from django.contrib import admin
from .models import TipoPosicion, Almacenamiento
from .models import EstadoInventario, InventarioUnidad
from .models import InventarioResumenDiario, InventarioResumenDiarioDetalle
from .models import generar_resumen_diario_inventario
from .models import generar_resumen_diario_inventario_detalle

def generar_resumen_diario_action(modeladmin, request, queryset):
    generar_resumen_diario_inventario()
    generar_resumen_diario_inventario_detalle()

    modeladmin.message_user(
        request,
        "Resumen diario de inventario generado correctamente."
    )

generar_resumen_diario_action.short_description = "Generar resumen diario de inventario"


@admin.register(TipoPosicion)
class TipoPosicionAdmin(admin.ModelAdmin):
    list_display = ('id', 'equipo_almacenamiento_fk', 'fila', 'columna', 'ocupada')
    list_filter = ('ocupada', 'equipo_almacenamiento_fk')
    search_fields = ('fila', 'columna', 'equipo_almacenamiento_fk__nombre')
    
    # 🚀 NUEVO: Permite que las posiciones se busquen rápidamente desde el formulario de Almacenamiento
    search_fields = ('id', 'fila', 'columna', 'equipo_almacenamiento_fk__nombre')


@admin.register(Almacenamiento)
class AlmacenamientoAdmin(admin.ModelAdmin):
    # Campos del formulario de asignación en nevera
    fields = (
        'tipo_posicion_fk',
        'estado',
        'bolsa_hija_fk',
        'inventario_pediatrico_fk',
        'inventario_str_fk',
        'inventario_lavado_fk',
        'fecha_liberacion'
    )
    
    # 🛡️ OPTIMIZACIÓN CRÍTICA: Evita combos desplegables pesados convirtiéndolos en buscadores rápidos.
    # Nota: Asegúrate de que los admins de 'BolsaHija', 'InventarioPediatrico', etc., tengan 'search_fields' definidos.
    autocomplete_fields = [
        'tipo_posicion_fk', 
        'bolsa_hija_fk', 
        'inventario_pediatrico_fk', 
        'inventario_str_fk', 
        'inventario_lavado_fk'
    ]
    
    # 🔒 PROTECCIÓN: El estado lo maneja el método save() del modelo automáticamente
    readonly_fields = ('estado',)
    
    # Columnas dinámicas en el listado de inventario de neveras
    list_display = (
        'id', 
        'tipo_posicion_fk', 
        'get_codigo_unidad', 
        'get_tipo_unidad', 
        'estado', 
        'fecha_liberacion'
    )
    
    list_filter = ('estado', 'tipo_posicion_fk__equipo_almacenamiento_fk')
    
    # Buscador optimizado para pistolas lectoras en nevera
    search_fields = (
        'tipo_posicion_fk__fila',
        'tipo_posicion_fk__columna',
        'bolsa_hija_fk__codigo_hijo',
        'inventario_pediatrico_fk__codigo_barras_pediatrico',
        'inventario_str_fk__codigo_barras_str',
        'inventario_lavado_fk__codigo_barras_lavado'
    )

    # Métodos auxiliares para renderizar los datos polimórficos en la tabla
    @admin.display(description='Código Hemocomponente')
    def get_codigo_unidad(self, obj):
        if obj.bolsa_hija_fk: return obj.bolsa_hija_fk.codigo_hijo
        if obj.inventario_pediatrico_fk: return obj.inventario_pediatrico_fk.codigo_barras_pediatrico
        if obj.inventario_str_fk: return obj.inventario_str_fk.codigo_barras_str
        if obj.inventario_lavado_fk: return obj.inventario_lavado_fk.codigo_barras_lavado
        return "Vacío"

    @admin.display(description='Tipo de Producto')
    def get_tipo_unidad(self, obj):
        if obj.bolsa_hija_fk: return "Fraccionamiento Primario"
        if obj.inventario_pediatrico_fk: return "Pediátrico"
        if obj.inventario_str_fk: return "STR (Reconstituida)"
        if obj.inventario_lavado_fk: return "Lavado"
        return "Sin Unidad"
    

@admin.register(EstadoInventario)
class EstadoInventarioAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre_estado')
    search_fields = ('nombre_estado',)

@admin.register(InventarioUnidad)
class InventarioUnidadAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'codigo_barra',
        'tipo_unidad',
        'estado_inventario_fk',
        'fecha_vencimiento',
        'estado_vencimiento',
        'fecha_estado_actual',
    )

    list_filter = (
        'estado_inventario_fk',
    )

    search_fields = (
        'bolsa_hija_fk__codigo_hijo',
        'inventario_pediatrico_fk__codigo_barras_pediatrico',
        'inventario_str_fk__codigo_barras_str',
        'inventario_lavado_fk__codigo_barras_lavado',
    )

    def codigo_barra(self, obj):
        return str(obj)

    codigo_barra.short_description = "Código de barra"

    def tipo_unidad(self, obj):
        if obj.bolsa_hija_fk:
            return "Bolsa hija"
        elif obj.inventario_pediatrico_fk:
            return "Pediátrico"
        elif obj.inventario_str_fk:
            return "STR"
        elif obj.inventario_lavado_fk:
            return "Lavado"
        return "-"

    tipo_unidad.short_description = "Tipo de unidad"

    def fecha_vencimiento(self, obj):
        return obj.obtener_fecha_vencimiento()

    fecha_vencimiento.short_description = "Fecha vencimiento"

    def estado_vencimiento(self, obj):
        if obj.esta_vencida():
            return "VENCIDO"
        return "VIGENTE"

    estado_vencimiento.short_description = "Vencimiento"


@admin.register(InventarioResumenDiario)
class InventarioResumenDiarioAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'fecha',
        'estado_inventario_fk',
        'total',
    )

    list_filter = (
        'fecha',
        'estado_inventario_fk',
    )

    actions = [generar_resumen_diario_action]


@admin.register(InventarioResumenDiarioDetalle)
class InventarioResumenDiarioDetalleAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'fecha',
        'estado_inventario_fk',
        'tipo_hemocomponente_fk',
        'grupo_sanguineo_fk',
        'total',
    )

    list_filter = (
        'fecha',
        'estado_inventario_fk',
        'tipo_hemocomponente_fk',
        'grupo_sanguineo_fk',
    )

    actions = [generar_resumen_diario_action]

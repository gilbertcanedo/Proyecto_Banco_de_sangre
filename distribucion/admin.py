
from django import forms
from django.contrib import admin
from django.utils.html import format_html
from django.apps import apps
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from .models import Distribucion, DistribucionDetalle, DistribucionUnidadesEscaneadas
from produccion.models import BolsaHija
from procesamiento.models import InventarioPediatrico, InventarioStr, InventarioLavado
from .models import AnulacionDistribucion

# =====================================================================
# 0. FORMULARIO INTELIGENTE PARA UNIFICAR ESCANEO (PISTOLA)
# =====================================================================
class UnidadesEscaneadasAdminForm(forms.ModelForm):
    # El ÚNICO campo de texto que usará la pistola lectora
    codigo_escaneado = forms.CharField(
        label="Escanear Código de Barras",
        required=False,
        widget=forms.TextInput(attrs={'style': 'width: 250px;', 'placeholder': 'Escanee el producto aquí...', 'autofocus': 'autofocus'})
    )

    class Meta:
        model = DistribucionUnidadesEscaneadas
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Si ya existe el registro, cargamos el código correspondiente en la caja única
        if self.instance and self.instance.pk:
            if self.instance.bolsa_hija_fk:
                self.fields['codigo_escaneado'].initial = self.instance.bolsa_hija_fk.codigo_hijo
            elif self.instance.inventario_pediatrico_fk:
                self.fields['codigo_escaneado'].initial = self.instance.inventario_pediatrico_fk.codigo_barras_pediatrico
            elif self.instance.inventario_str_fk:
                self.fields['codigo_escaneado'].initial = self.instance.inventario_str_fk.codigo_barras_str
            elif self.instance.inventario_lavado_fk:
                self.fields['codigo_escaneado'].initial = self.instance.inventario_lavado_fk.codigo_barras_lavado

    def clean(self):
        cleaned_data = super().clean()
        codigo = cleaned_data.get('codigo_escaneado')

        if codigo:
            # 1. Reseteamos tanto el cleaned_data como la instancia actual
            self.cleaned_data['bolsa_hija_fk'] = None
            self.cleaned_data['inventario_pediatrico_fk'] = None
            self.cleaned_data['inventario_str_fk'] = None
            self.cleaned_data['inventario_lavado_fk'] = None
            
            self.instance.bolsa_hija_fk = None
            self.instance.inventario_pediatrico_fk = None
            self.instance.inventario_str_fk = None
            self.instance.inventario_lavado_fk = None

            # 🔎 RASTREO AUTOMÁTICO EN LOS 4 INVENTARIOS (Inyectando en data e instancia)
            bolsa_hija = BolsaHija.objects.filter(codigo_hijo=codigo).first()
            if bolsa_hija:
                self.cleaned_data['bolsa_hija_fk'] = bolsa_hija
                self.instance.bolsa_hija_fk = bolsa_hija  # 👈 Sincronización para el modelo
                return cleaned_data

            pediatrico = InventarioPediatrico.objects.filter(codigo_barras_pediatrico=codigo).first()
            if pediatrico:
                self.cleaned_data['inventario_pediatrico_fk'] = pediatrico
                self.instance.inventario_pediatrico_fk = pediatrico  # 👈 Sincronización para el modelo
                return cleaned_data

            reconstituida = InventarioStr.objects.filter(codigo_barras_str=codigo).first()
            if reconstituida:
                self.cleaned_data['inventario_str_fk'] = reconstituida
                self.instance.inventario_str_fk = reconstituida  # 👈 Sincronización para el modelo
                return cleaned_data

            lavado = InventarioLavado.objects.filter(codigo_barras_lavado=codigo).first()
            if lavado:
                self.cleaned_data['inventario_lavado_fk'] = lavado
                self.instance.inventario_lavado_fk = lavado  # 👈 Sincronización para el modelo
                return cleaned_data

            raise ValidationError(f"El código '{codigo}' no corresponde a ninguna unidad activa en el inventario global.")
        
        elif not self.instance.pk:
            raise ValidationError("Debe escanear un código de barras para poder procesar la unidad.")

        return cleaned_data

# =====================================================================
# 1. INLINE DE UNIDADES ESCANEADAS (Sub-tabla optimizada dentro de Detalles)
# =====================================================================
class DistribucionUnidadesEscaneadasInline(admin.TabularInline):
    model = DistribucionUnidadesEscaneadas
    form = UnidadesEscaneadasAdminForm # Usamos el formulario inteligente también en la subtabla
    fk_name = 'distribucion_detalle_fk'
    extra = 1
    
    # 🌟 Mostrar solo lo necesario para que no se desborde horizontalmente
    fields = ['codigo_escaneado', 'tipo_tarifa_fk', 'precio_unitario_aplicado', 'escaneado_en']
    readonly_fields = ['precio_unitario_aplicado', 'escaneado_en']


# =====================================================================
# 2. INLINE DEL DETALLE DE DISTRIBUCIÓN (Sub-tabla dentro de Distribución)
# =====================================================================
class DistribucionDetalleInline(admin.TabularInline):
    model = DistribucionDetalle
    extra = 1
    fields = ['tipo_hemocomponente_fk', 'grupo_sanguineo_fk', 'cantidad_solicitada', 'cantidad_entregada', 'precio_total_fila']
    autocomplete_fields = ['tipo_hemocomponente_fk', 'grupo_sanguineo_fk']


# =====================================================================
# 3. REGISTRO DE DISTRIBUCIÓN (Cabecera Principal)
# =====================================================================
@admin.register(Distribucion)
class DistribucionAdmin(admin.ModelAdmin):
    list_display = ['id', 'numero_solicitud', 'fecha_entrega', 'hora_entrega', 'unidad_transfusional_fk', 'tipo_cambio']
    list_filter = ['fecha_entrega', 'unidad_transfusional_fk']
    search_fields = ['numero_solicitud']
    autocomplete_fields = ['unidad_transfusional_fk']
    date_hierarchy = 'fecha_entrega'
    inlines = [DistribucionDetalleInline]


# =====================================================================
# 4. REGISTRO DE DETALLE DE DISTRIBUCIÓN (Formulario de Escaneo)
# =====================================================================
@admin.register(DistribucionDetalle)
class DistribucionDetalleAdmin(admin.ModelAdmin):
    list_display = ['id', 'distribucion_fk', 'tipo_hemocomponente_fk', 'grupo_sanguineo_fk', 'cantidad_solicitada', 'cantidad_entregada', 'precio_total_fila']
    list_editable = ['cantidad_solicitada', 'cantidad_entregada']
    search_fields = ['distribucion_fk__numero_solicitud', 'tipo_hemocomponente_fk__codigo']  
    autocomplete_fields = ['distribucion_fk', 'tipo_hemocomponente_fk', 'grupo_sanguineo_fk']
    inlines = [DistribucionUnidadesEscaneadasInline]


# ==============================================================================
# 5. REGISTRO INDEPENDIENTE DE UNIDADES ESCANEADAS CORREGIDO
# ==============================================================================
@admin.register(DistribucionUnidadesEscaneadas)
class DistribucionUnidadesEscaneadasAdmin(admin.ModelAdmin):
    form = UnidadesEscaneadasAdminForm # Enlazamos el interceptor de la pistola lectora
    
    fields = (
        'distribucion_detalle_fk',
        'codigo_escaneado',         # 👁️ EL ÚNICO CAMPO QUE VERÁ EL OPERADOR
        'ver_precios_disponibles',   
        'tipo_tarifa_fk',            
        'precio_unitario_aplicado',  
    )
    
    readonly_fields = ('ver_precios_disponibles', 'precio_unitario_aplicado')
    
    list_display = (
        'id', 
        'distribucion_detalle_fk', 
        'get_codigo_barras',          
        'get_tipo_inventario',        
        'tipo_tarifa_fk', 
        'precio_unitario_aplicado', 
        'escaneado_en'
    )
    
    search_fields = (
        'distribucion_detalle_fk__id',
        'bolsa_hija_fk__codigo_hijo', 
        'inventario_pediatrico_fk__codigo_barras_pediatrico',
        'inventario_str_fk__codigo_barras_str',
        'inventario_lavado_fk__codigo_barras_lavado'
    )

    @admin.display(description="Precios Disponibles (Catálogo de Costos)")
    def ver_precios_disponibles(self, obj):
        if not obj or not obj.pk:
            return "Elige y guarda una unidad primero para calcular el catálogo visual de precios."
            
        try:
            if obj.bolsa_hija_fk:
                componente = obj.bolsa_hija_fk.tipo_hemocomponente_fk
                volumen = obj.bolsa_hija_fk.volumen_fk
            elif obj.inventario_pediatrico_fk:
                componente = obj.inventario_pediatrico_fk.tipo_hemocomponente
                volumen = obj.inventario_pediatrico_fk.volumen
            elif obj.inventario_str_fk:
                componente = obj.inventario_str_fk.tipo_hemocomponente
                volumen = obj.inventario_str_fk.volumen
            elif obj.inventario_lavado_fk:
                componente = obj.inventario_lavado_fk.tipo_hemocomponente
                volumen = obj.inventario_lavado_fk.volumen
            else:
                return "Seleccione una unidad de cualquier inventario disponible."
                
        except (AttributeError, ObjectDoesNotExist):
            return "Elige y guarda una unidad primero para calcular el catálogo visual de precios."
        
        HemocomponenteCosto = apps.get_model('productos', 'HemocomponenteCosto')
        costos = HemocomponenteCosto.objects.filter(
            tipo_hemocomponente_fk=componente,
            volumen_fk=volumen
        )
        
        if costos.exists():
            html = """
            <div style='background: #f8f9fa; border: 1px solid #ccd1d9; border-radius: 6px; padding: 12px; max-width: 500px;'>
                <p style='margin-top:0; margin-bottom: 8px; color: #555;'>
                    💡 <b>Información de la unidad:</b> {comp} ({vol})
                </p>
                <table style='width:100%; border-collapse: collapse;'>
                    <thead>
                        <tr style='border-bottom: 2px solid #dee2e6; background: #e9ecef;'>
                            <th style='padding: 6px 10px; text-align: left; font-size: 12px;'>Tipo de Tarifa</th>
                            <th style='padding: 6px 10px; text-align: right; font-size: 12px;'>Precio Unitario</th>
                        </tr>
                    </thead>
                    <tbody>
            """.format(comp=componente, vol=volumen)
            
            for c in costos:
                html += f"""
                        <tr style='border-bottom: 1px solid #dee2e6;'>
                            <td style='padding: 6px 10px;'>{c.tipo_tarifa_fk}</td>
                            <td style='padding: 6px 10px; text-align: right; color: #28a745;'><b>${c.precio}</b></td>
                        </tr>
                """
            html += "</tbody></table></div>"
            return format_html(html)
        
        return format_html("<span style='color: #dc3545;'>⚠️ No hay tarifas configuradas para este componente y volumen.</span>")

    @admin.display(description='Código Escaneado')
    def get_codigo_barras(self, obj):
        if obj.bolsa_hija_fk: return obj.bolsa_hija_fk.codigo_hijo
        if obj.inventario_pediatrico_fk: return obj.inventario_pediatrico_fk.codigo_barras_pediatrico
        if obj.inventario_str_fk: return obj.inventario_str_fk.codigo_barras_str
        if obj.inventario_lavado_fk: return obj.inventario_lavado_fk.codigo_barras_lavado
        return "Sin asignar"

    @admin.display(description='Tipo Componente')
    def get_tipo_inventario(self, obj):
        if obj.bolsa_hija_fk: return "Fraccionamiento Primario"
        if obj.inventario_pediatrico_fk: return "Pediátrico"
        if obj.inventario_str_fk: return "STR (Reconstituida)"
        if obj.inventario_lavado_fk: return "Lavado"
        return "-"


@admin.register(AnulacionDistribucion)
class AnulacionDistribucionAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'fecha_anulacion',
        'distribucion_unidad_fk',
        'usuario_responsable_fk',
    )

    search_fields = (
        'motivo_anulacion',
        'distribucion_unidad_fk__bolsa_hija_fk__codigo_hijo',
        'distribucion_unidad_fk__inventario_pediatrico_fk__codigo_barras_pediatrico',
        'distribucion_unidad_fk__inventario_str_fk__codigo_barras_str',
        'distribucion_unidad_fk__inventario_lavado_fk__codigo_barras_lavado',
    )

    list_filter = (
        'fecha_anulacion',
        'usuario_responsable_fk',
    )





from django.contrib import admin

# Register your models here.
from django import forms
from django.contrib import admin
from django.utils.html import format_html
from django.apps import apps
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from .models import ReservaHemocomponente
from .models import AnulacionEntregaPaciente

# 📦 Importamos tus nuevos modelos de la misma aplicación local
from .models import Hospital, TipoPaciente, EntregaPaciente, EntregaPacienteDetalle, EntregaPacienteUnidades

# 🧬 Importamos las tablas de los 4 inventarios globales para el rastreo de la pistola lectora
from produccion.models import BolsaHija
from procesamiento.models import InventarioPediatrico, InventarioStr, InventarioLavado
from .models import AnulacionReservaHemocomponente


# =====================================================================
# 0. FORMULARIO INTELIGENTE PARA UNIFICAR ESCANEO (PISTOLA LECTORA)
# =====================================================================
class PacienteUnidadesAdminForm(forms.ModelForm):
    # El ÚNICO campo de texto que capturará el disparo de la lectora de barras
    codigo_escaneado = forms.CharField(
        label="Escanear Código de Barras (Paciente)",
        required=False,
        widget=forms.TextInput(attrs={
            'style': 'width: 280px; border: 2px solid #007bff; font-weight: bold;', 
            'placeholder': 'Escanee el código de barras aquí...', 
            'autofocus': 'autofocus'
        })
    )

    class Meta:
        model = EntregaPacienteUnidades
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Si el registro ya existe en Base de Datos, precargamos su código en la caja única de texto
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
            # 🧼 Limpieza preventiva: Reseteamos los campos polimórficos de la instancia y los datos validados
            for campo in ['bolsa_hija_fk', 'inventario_pediatrico_fk', 'inventario_str_fk', 'inventario_lavado_fk']:
                self.cleaned_data[campo] = None
                setattr(self.instance, campo, None)

            # 🔎 RASTREO AUTOMÁTICO EN CASCADA (Mapeo Polimórfico)
            
            # 1. Fraccionamiento Primario
            bolsa_hija = BolsaHija.objects.filter(codigo_hijo=codigo).first()
            if bolsa_hija:
                self.cleaned_data['bolsa_hija_fk'] = bolsa_hija
                self.instance.bolsa_hija_fk = bolsa_hija
                return cleaned_data

            # 2. Pediátrico
            pediatrico = InventarioPediatrico.objects.filter(codigo_barras_pediatrico=codigo).first()
            if pediatrico:
                self.cleaned_data['inventario_pediatrico_fk'] = pediatrico
                self.instance.inventario_pediatrico_fk = pediatrico
                return cleaned_data

            # 3. STR (Reconstituida)
            reconstituida = InventarioStr.objects.filter(codigo_barras_str=codigo).first()
            if reconstituida:
                self.cleaned_data['inventario_str_fk'] = reconstituida
                self.instance.inventario_str_fk = reconstituida
                return cleaned_data

            # 4. Lavado
            lavado = InventarioLavado.objects.filter(codigo_barras_lavado=codigo).first()
            if lavado:
                self.cleaned_data['inventario_lavado_fk'] = lavado
                self.instance.inventario_lavado_fk = lavado
                return cleaned_data

            # 🚨 Si llega aquí, el código no existe en ningún lado
            raise ValidationError(f"El código '{codigo}' no corresponde a ninguna unidad activa en el inventario global.")
        
        elif not self.instance.pk:
            raise ValidationError("Debe escanear un código de barras válido para procesar la unidad.")

        return cleaned_data


# =====================================================================
# 1. INLINE DE UNIDADES ESCANEADAS (Sub-tabla de códigos de barras)
# =====================================================================
class EntregaPacienteUnidadesInline(admin.TabularInline):
    model = EntregaPacienteUnidades
    form = PacienteUnidadesAdminForm
    fk_name = 'entrega_detalle_fk'
    extra = 1
    fields = ['codigo_escaneado', 'tipo_tarifa_fk', 'usuario_registro_fk', 'precio_unitario_aplicado', 'escaneado_en']
    readonly_fields = ['precio_unitario_aplicado', 'escaneado_en']
    autocomplete_fields = ['usuario_registro_fk']


# =====================================================================
# 2. INLINE DEL DETALLE DE ENTREGA (Sub-tabla de requerimientos clínicos)
# =====================================================================
class EntregaPacienteDetalleInline(admin.TabularInline):
    model = EntregaPacienteDetalle
    extra = 1
    fields = ['tipo_hemocomponente_fk', 'grupo_sanguineo_fk', 'cantidad_solicitada', 'cantidad_entregada', 'precio_total_fila']
    autocomplete_fields = ['tipo_hemocomponente_fk', 'grupo_sanguineo_fk']


# =====================================================================
# 3. REGISTRO DE AUXILIARES LOCALES (Catálogos Internos)
# =====================================================================
@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre', 'ubicacion', 'numero']
    search_fields = ['nombre']  # 👈 Requerido para el funcionamiento de autocomplete_fields


@admin.register(TipoPaciente)
class TipoPacienteAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre', 'caracteristica']
    search_fields = ['nombre']  # 👈 Requerido para el funcionamiento de autocomplete_fields


# =====================================================================
# 4. REGISTRO MAESTRO DE CONTROL PRINCIPAL (Cabecera del Paciente)
# =====================================================================
@admin.register(EntregaPaciente)
class EntregaPacienteAdmin(admin.ModelAdmin):
    list_display = ['id', 'numero_solicitud', 'nombre_paciente', 'documento', 'hospital_fk', 'fecha_entrega']
    list_filter = ['fecha_entrega', 'hospital_fk', 'tipo_paciente_fk']
    search_fields = ['numero_solicitud', 'nombre_paciente', 'documento']
    autocomplete_fields = ['hospital_fk', 'tipo_paciente_fk']  # Buscadores dinámicos fluidos
    date_hierarchy = 'fecha_entrega'
    inlines = [EntregaPacienteDetalleInline]


# =====================================================================
# 5. REGISTRO DE DETALLES CLÍNICOS (Pantalla de Carga de Escaneos)
# =====================================================================
@admin.register(EntregaPacienteDetalle)
class EntregaPacienteDetalleAdmin(admin.ModelAdmin):
    list_display = ['id', 'entrega_fk', 'tipo_hemocomponente_fk', 'grupo_sanguineo_fk', 'cantidad_solicitada', 'cantidad_entregada', 'precio_total_fila']
    list_editable = ['cantidad_solicitada', 'cantidad_entregada']
    search_fields = ['entrega_fk__numero_solicitud', 'entrega_fk__nombre_paciente', 'tipo_hemocomponente_fk__codigo']  
    autocomplete_fields = ['entrega_fk', 'tipo_hemocomponente_fk', 'grupo_sanguineo_fk']
    inlines = [EntregaPacienteUnidadesInline]


# ==============================================================================
# 6. HISTORIAL / AUDITORÍA INDEPENDIENTE DE COMPONENTES ENTREGADOS
# ==============================================================================
@admin.register(EntregaPacienteUnidades)
class EntregaPacienteUnidadesAdmin(admin.ModelAdmin):
    form = PacienteUnidadesAdminForm
    
    fields = (
        'entrega_detalle_fk',
        'codigo_escaneado',
        'usuario_registro_fk',
        'ver_precios_disponibles',   
        'tipo_tarifa_fk',            
        'precio_unitario_aplicado',  
    )
    
    readonly_fields = ('ver_precios_disponibles', 'precio_unitario_aplicado')
    autocomplete_fields = ['entrega_detalle_fk', 'usuario_registro_fk']
    
    list_display = (
        'id', 
        'entrega_detalle_fk', 
        'get_codigo_barras',          
        'get_tipo_inventario',        
        'tipo_tarifa_fk', 
        'precio_unitario_aplicado', 
        'escaneado_en'
    )
    
    search_fields = (
        'entrega_detalle_fk__id',
        'bolsa_hija_fk__codigo_hijo', 
        'inventario_pediatrico_fk__codigo_barras_pediatrico',
        'inventario_str_fk__codigo_barras_str',
        'inventario_lavado_fk__codigo_barras_lavado'
    )

    @admin.display(description="Tarifas Disponibles en Catálogo")
    def ver_precios_disponibles(self, obj):
        if not obj or not obj.pk:
            return "Asigne y guarde una unidad primero para ver sus tarifas configuradas."
            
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
                return "Seleccione una unidad del inventario activa."
                
        except (AttributeError, ObjectDoesNotExist):
            return "Asigne y guarde una unidad primero para ver sus tarifas configuradas."
        
        # Consultamos dinámicamente la matriz de costos global
        HemocomponenteCosto = apps.get_model('productos', 'HemocomponenteCosto')
        costos = HemocomponenteCosto.objects.filter(
            tipo_hemocomponente_fk=componente,
            volumen_fk=volumen
        )
        
        if costos.exists():
            html = """
            <div style='background: #f8f9fa; border: 1px solid #ccd1d9; border-radius: 6px; padding: 12px; max-width: 500px;'>
                <p style='margin-top:0; margin-bottom: 8px; color: #555;'>
                    💡 <b>Especificación de Unidad:</b> {comp} ({vol})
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
        
        return format_html("<span style='color: #dc3545;'>⚠️ No hay tarifas configuradas para este componente y volumen en el catálogo de productos.</span>")

    @admin.display(description='Código Único Barras')
    def get_codigo_barras(self, obj):
        if obj.bolsa_hija_fk: return obj.bolsa_hija_fk.codigo_hijo
        if obj.inventario_pediatrico_fk: return obj.inventario_pediatrico_fk.codigo_barras_pediatrico
        if obj.inventario_str_fk: return obj.inventario_str_fk.codigo_barras_str
        if obj.inventario_lavado_fk: return obj.inventario_lavado_fk.codigo_barras_lavado
        return "No asignado"

    @admin.display(description='Categoría Inventario')
    def get_tipo_inventario(self, obj):
        if obj.bolsa_hija_fk: return "Fraccionamiento Primario"
        if obj.inventario_pediatrico_fk: return "Pediátrico"
        if obj.inventario_str_fk: return "STR (Reconstituida)"
        if obj.inventario_lavado_fk: return "Lavado"
        return "-"
    
@admin.register(ReservaHemocomponente)
class ReservaHemocomponenteAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'fecha_reserva',
        'nombre_paciente',
        'documento_paciente',
        'bolsa_hija_fk',
        'inventario_pediatrico_fk',
        'inventario_str_fk',
        'inventario_lavado_fk',
        'usuario_responsable_fk',
    )

    search_fields = (
        'nombre_paciente',
        'documento_paciente',
        'bolsa_hija_fk__codigo_hijo',
        'inventario_pediatrico_fk__codigo_barras_pediatrico',
        'inventario_str_fk__codigo_barras_str',
        'inventario_lavado_fk__codigo_barras_lavado',
    )

    list_filter = (
        'fecha_reserva',
        'usuario_responsable_fk',
    )    



@admin.register(AnulacionReservaHemocomponente)
class AnulacionReservaHemocomponenteAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'fecha_anulacion',
        'reserva_fk',
        'usuario_responsable_fk',
    )

    search_fields = (
        'reserva_fk__nombre_paciente',
        'reserva_fk__documento_paciente',
        'motivo_anulacion',
    )

    list_filter = (
        'fecha_anulacion',
        'usuario_responsable_fk',
    )


@admin.register(AnulacionEntregaPaciente)
class AnulacionEntregaPacienteAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'fecha_anulacion',
        'entrega_unidad_fk',
        'usuario_responsable_fk',
    )

    search_fields = (
        'motivo_anulacion',
        'entrega_unidad_fk__bolsa_hija_fk__codigo_hijo',
        'entrega_unidad_fk__inventario_pediatrico_fk__codigo_barras_pediatrico',
        'entrega_unidad_fk__inventario_str_fk__codigo_barras_str',
        'entrega_unidad_fk__inventario_lavado_fk__codigo_barras_lavado',
    )

    list_filter = (
        'fecha_anulacion',
        'usuario_responsable_fk',
    )
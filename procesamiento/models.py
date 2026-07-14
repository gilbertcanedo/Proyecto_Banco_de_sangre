from django.db import models
from django.core.exceptions import ValidationError

# ========================================================
# Cabecera del Proceso Clínico Pediátrico
# ========================================================
class ProcesoPediatrico(models.Model):
    # 🛡️ CORREGIDO: Apunta a 'produccion.BolsaHija' (Nombre de la clase real)
    bolsa_madre_origen = models.ForeignKey('produccion.BolsaHija', on_delete=models.PROTECT, db_column='bolsa_madre_origen_FK')
    fecha_proceso = models.DateTimeField(auto_now_add=True)  
    usuario_responsable = models.ForeignKey('personal.PersonalResponsable', on_delete=models.PROTECT, db_column='usuario_responsable_FK')

    class Meta:
        db_table = 'proceso_pediatrico'


# ========================================================
# 2. Nevera / Inventario Pediátrico
# ========================================================
class InventarioPediatrico(models.Model):
    proceso_pediatrico = models.ForeignKey(ProcesoPediatrico, on_delete=models.CASCADE, db_column='proceso_pediatrico_FK')
    codigo_barras_pediatrico = models.CharField(max_length=50, unique=True)
    
    variante_hemocomponente = models.ForeignKey('productos.VarianteHemocomponente', on_delete=models.PROTECT, null=True, blank=True, db_column='variante_hemocomponente_FK')
    donante = models.CharField(max_length=150, null=True, blank=True)
    codigo_donante = models.CharField(max_length=50, null=True, blank=True, db_column='codigo_donante')
    lote = models.CharField(max_length=50, null=True, blank=True)
    tubuladura = models.CharField(max_length=50, null=True, blank=True)
    
    # 🛡️ CORREGIDO: Apunta a 'base.GrupoSanguineo' igual que tu BolsaHija
    id_grupo_sanguineo = models.ForeignKey('base.GrupoSanguineo', on_delete=models.PROTECT, db_column='id_grupo_sanguineo')
    tipo_hemocomponente = models.ForeignKey('productos.TipoHemocomponente', on_delete=models.PROTECT, db_column='tipo_hemocomponente_FK')
    fecha_fraccionamiento = models.DateField()
    hora_fraccionamiento = models.TimeField(null=True, blank=True)
    volumen = models.ForeignKey('productos.Volumen', on_delete=models.PROTECT, db_column='volumen_FK')
    fecha_vencimiento = models.DateField()
    hora_vencimiento = models.TimeField(null=True, blank=True)
    estado = models.CharField(max_length=20, default='DISPONIBLE')

    class Meta:
        db_table = 'inventario_pediatrico'
        indexes = [
            models.Index(fields=['fecha_vencimiento'], name='idx_pediatrico_vencimiento'),
            models.Index(fields=['tipo_hemocomponente'], name='idx_pediatrico_hemoc'),
            models.Index(fields=['id_grupo_sanguineo'], name='idx_pediatrico_grupo'),
        ]

    def save(self, *args, **kwargs):
        is_new = self.pk is None

        super().save(*args, **kwargs)

        if is_new:
            from inventario.models import InventarioUnidad, EstadoInventario

            estado = EstadoInventario.objects.get(nombre_estado="EN ALMACEN")

            InventarioUnidad.objects.create(
                inventario_pediatrico_fk=self,
                estado_inventario_fk=estado
            )
             


# ========================================================
# Nevera / Inventario STR (Sangre Total Reconstituida)
# ========================================================
class InventarioStr(models.Model):
    codigo_barras_str = models.CharField(max_length=50, unique=True)
    
    # 🛡️ CORREGIDO: Ambos apuntan a la clase 'produccion.BolsaHija'
    bolsa_globulos = models.ForeignKey('produccion.BolsaHija', on_delete=models.PROTECT, db_column='bolsa_globulos_FK', related_name='str_globulos')
    bolsa_plasma = models.ForeignKey('produccion.BolsaHija', on_delete=models.PROTECT, db_column='bolsa_plasma_FK', related_name='str_plasma')
    
    variante_hemocomponente = models.ForeignKey('productos.VarianteHemocomponente', on_delete=models.PROTECT, null=True, blank=True, db_column='variante_hemocomponente_FK')
    donante = models.CharField(max_length=150, null=True, blank=True)
    codigo_donante = models.CharField(max_length=50, null=True, blank=True, db_column='codigo_donante')
    lote = models.CharField(max_length=50, null=True, blank=True)
    tubuladura = models.CharField(max_length=50, null=True, blank=True)
    
    # 🛡️ CORREGIDO: Apunta a 'base.GrupoSanguineo'
    id_grupo_sanguineo = models.ForeignKey('base.GrupoSanguineo', on_delete=models.PROTECT, db_column='id_grupo_sanguineo')
    tipo_hemocomponente = models.ForeignKey('productos.TipoHemocomponente', on_delete=models.PROTECT, db_column='tipo_hemocomponente_FK')
    fecha_reconstitucion = models.DateField()
    hora_reconstitucion = models.TimeField(null=True, blank=True)
    volumen = models.ForeignKey('productos.Volumen', on_delete=models.PROTECT, db_column='volumen_FK')
    fecha_vencimiento = models.DateField()
    hora_vencimiento = models.TimeField()  
    estado = models.CharField(max_length=20, default='DISPONIBLE')

    class Meta:
        db_table = 'inventario_str'
        indexes = [
            models.Index(fields=['fecha_vencimiento'], name='idx_str_vencimiento'),
            models.Index(fields=['tipo_hemocomponente'], name='idx_str_hemoc'),
            models.Index(fields=['id_grupo_sanguineo'], name='idx_str_grupo'),
        ]

    def save(self, *args, **kwargs):
        is_new = self.pk is None

        super().save(*args, **kwargs)

        if is_new:
            from inventario.models import InventarioUnidad, EstadoInventario

            estado = EstadoInventario.objects.get(nombre_estado="EN ALMACEN")

            InventarioUnidad.objects.create(
                inventario_str_fk=self,
                estado_inventario_fk=estado
            )    


# ========================================================
# Nevera / Inventario de Productos Lavados
# ========================================================
class InventarioLavado(models.Model):
    codigo_barras_lavado = models.CharField(max_length=50, unique=True)
    
    # 🛡️ CORREGIDO: Apunta a la clase 'produccion.BolsaHija'
    bolsa_origen = models.ForeignKey('produccion.BolsaHija', on_delete=models.PROTECT, db_column='bolsa_origen_FK')
    variante_hemocomponente = models.ForeignKey('productos.VarianteHemocomponente', on_delete=models.PROTECT, null=True, blank=True, db_column='variante_hemocomponente_FK')
    donante = models.CharField(max_length=150, null=True, blank=True)
    codigo_donante = models.CharField(max_length=50, null=True, blank=True, db_column='codigo_donante')
    lote = models.CharField(max_length=50, null=True, blank=True)
    tubuladura = models.CharField(max_length=50, null=True, blank=True)
    
    # 🛡️ CORREGIDO: Apunta a 'base.GrupoSanguineo'
    id_grupo_sanguineo = models.ForeignKey('base.GrupoSanguineo', on_delete=models.PROTECT, db_column='id_grupo_sanguineo')
    tipo_hemocomponente = models.ForeignKey('productos.TipoHemocomponente', on_delete=models.PROTECT, db_column='tipo_hemocomponente_FK')
    volumen = models.ForeignKey('productos.Volumen', on_delete=models.PROTECT, db_column='volumen_FK')
    fecha_lavado = models.DateField()
    fecha_vencimiento = models.DateField()
    hora_vencimiento = models.TimeField()
    estado = models.CharField(max_length=20, default='DISPONIBLE')

    class Meta:
        db_table = 'inventario_lavado'
        indexes = [
            models.Index(fields=['fecha_vencimiento'], name='idx_lavado_vencimiento'),
            models.Index(fields=['tipo_hemocomponente'], name='idx_lavado_hemoc'),
            models.Index(fields=['id_grupo_sanguineo'], name='idx_lavado_grupo'),
        ]

    def save(self, *args, **kwargs):
        is_new = self.pk is None

        super().save(*args, **kwargs)

        if is_new:
            from inventario.models import InventarioUnidad, EstadoInventario

            estado = EstadoInventario.objects.get(nombre_estado="EN ALMACEN")

            InventarioUnidad.objects.create(
                inventario_lavado_fk=self,
                estado_inventario_fk=estado
            )    
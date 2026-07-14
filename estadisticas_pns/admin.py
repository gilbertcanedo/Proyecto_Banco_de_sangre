from django.contrib import admin
from .models import ConfiguracionPNS


@admin.register(ConfiguracionPNS)
class ConfiguracionPNSAdmin(admin.ModelAdmin):
    list_display = ['banco_nombre', 'sector_salud', 'municipio', 'departamento']

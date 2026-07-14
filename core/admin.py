from django.contrib import admin
from core.models import ConfiguracionSitio, ConfiguracionPortada


@admin.register(ConfiguracionSitio)
class ConfiguracionSitioAdmin(admin.ModelAdmin):
    list_display = ["__str__", "logo"]

    def has_add_permission(self, request):
        return not ConfiguracionSitio.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ConfiguracionPortada)
class ConfiguracionPortadaAdmin(admin.ModelAdmin):
    list_display = ["__str__", "imagen_hero", "titulo_principal"]
    fieldsets = [
        ("Imágenes", {
            "fields": ["imagen_hero", "imagen_mision"],
            "description": "Hero: foto del edificio (1920×1080 px). Misión: foto de laboratorio/donación (800×600 px)."
        }),
        ("Textos del hero", {
            "fields": ["titulo_principal", "subtitulo", "descripcion"],
        }),
    ]

    def has_add_permission(self, request):
        return not ConfiguracionPortada.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

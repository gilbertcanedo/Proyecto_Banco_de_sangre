from django.contrib import admin

# Register your models here.

from .models import PersonalResponsable

@admin.register(PersonalResponsable)
class PersonalResponsableAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre', 'iniciales', 'telefono', 'numero_documento']
    search_fields = ['nombre', 'iniciales', 'numero_documento']
    list_filter = ['tipo_documento_fk']

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
# Create your views here.
def home(request):
    return render(request, "core/home.html")

def about(request):
    return render(request, "core/about.html")



def store(request):
    return render(request, "core/store.html")

def quiero_donar(request):
    return render(request, "core/quiero_donar.html")

#def contact(request):
 #   return render(request, "core/contact.html")



# --- FUNCIONES DE AYUDA ---
def es_banco(user):
    return user.groups.filter(name='Banco_de_Sangre').exists() or user.is_superuser

def es_transfusion(user):
    return user.groups.filter(name='Transfusion').exists() or user.is_superuser

def es_pns(user):
    return user.groups.filter(name='PNS').exists() or user.is_superuser

# --- EL SEMÁFORO (REDIRECCIÓN INICIAL) ---
@login_required
def vista_redireccion(request):
    user = request.user
    
    # 1. Superusuario (Tú) - Puedes enviarlo al inicio o al admin
    if user.is_superuser:
        return redirect('registro')

    # 2. Redirección por Grupos (Orden exacto que pediste)
    if user.groups.filter(name='Banco_de_Sangre').exists():
        return redirect('inventario:inventario_dashboard')

    elif user.groups.filter(name='Transfusion').exists():
        return redirect('registro')

    elif user.groups.filter(name='PNS').exists():
        return redirect('caratula_PNS')

    elif user.groups.filter(name='UnidadTransfusional').exists():
        return redirect('centros:portal_transfusional')

    # Sin grupo específico: el menú dinámico controla qué puede ver
    return redirect('inventario:inventario_dashboard')


from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.conf import settings

# --- 1. FUNCIONES DE AYUDA (Filtros de acceso) ---

def es_banco(user):
    return user.is_authenticated and (user.groups.filter(name='Banco_de_Sangre').exists() or user.is_superuser)

def es_transfusion(user):
    return user.is_authenticated and (user.groups.filter(name='Transfusion').exists() or user.is_superuser)

def es_pns(user):
    return user.is_authenticated and (user.groups.filter(name='PNS').exists() or user.is_superuser)


# --- 2. EL SEMÁFORO (REDIRECCIÓN INICIAL) ---

@login_required
def vista_redireccion(request):
    user = request.user
    
    # Si eres superusuario, te mandamos a registrar_transfusion
    if user.is_superuser:
        return redirect('registrar_transfusion') 

    # Redirección por Grupos 
    if user.groups.filter(name='Banco_de_Sangre').exists():
        return redirect('informe_banco_sangre')
    
    elif user.groups.filter(name='Transfusion').exists():
        return redirect('registrar_transfusion')
    
    elif user.groups.filter(name='PNS').exists():
        return redirect('caratula_PNS')

    # Si está logueado pero no tiene ningún grupo asignado, lo dejamos en una página de espera o error
    return render(request, 'agregados/login.html')


# --- 3. VISTAS PROTEGIDAS ---

# --- Grupo: Transfusión ---
@login_required
@user_passes_test(es_transfusion, login_url='vista_redireccion')
def registrar_transfusion(request):
    return render(request, 'panel/index.html')


# --- Grupo: Banco de Sangre (Añadida para evitar errores) ---
@login_required
@user_passes_test(es_banco, login_url='vista_redireccion')
def informe_banco_sangre(request):
    # Cambia 'panel/informe_banco.html' por la plantilla real que vayas a usar
    return render(request, 'panel/informe_banco.html') 


# --- Grupo: PNS (Añadida para evitar errores) ---
@login_required
@user_passes_test(es_pns, login_url='vista_redireccion')
def caratula_PNS(request):
    # Cambia 'panel/caratula_pns.html' por la plantilla real que vayas a usar
    return render(request, 'panel/caratula_pns.html')
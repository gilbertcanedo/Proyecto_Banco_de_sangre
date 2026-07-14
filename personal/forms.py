from django import forms
from django.contrib.auth.models import User, Group

from .models import PersonalResponsable


class PersonalResponsableForm(forms.ModelForm):
    usuario_fk = forms.ModelChoiceField(
        queryset=User.objects.filter(personal_responsable__isnull=True).order_by("username"),
        required=False,
        label="Usuario del sistema (opcional)",
        help_text="Solo se muestran usuarios que todavía no tienen un Personal Responsable asociado.",
        widget=forms.Select(attrs={"class": "form-control"}),
    )

    class Meta:
        model = PersonalResponsable
        fields = [
            "nombre", "iniciales", "direccion", "telefono", "celular",
            "tipo_documento_fk", "numero_documento",
            "cargo", "activo", "foto", "usuario_fk",
        ]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "iniciales": forms.TextInput(attrs={"class": "form-control", "maxlength": "6"}),
            "direccion": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "telefono": forms.TextInput(attrs={"class": "form-control"}),
            "celular": forms.TextInput(attrs={"class": "form-control"}),
            "tipo_documento_fk": forms.Select(attrs={"class": "form-control"}),
            "numero_documento": forms.TextInput(attrs={"class": "form-control"}),
            "cargo": forms.TextInput(attrs={"class": "form-control"}),
            "activo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "foto": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # En edición, el usuario ya asociado a ESTE registro debe seguir
        # apareciendo en el queryset (si no, el ModelChoiceField lo rechaza).
        if self.instance and self.instance.pk and self.instance.usuario_fk_id:
            self.fields["usuario_fk"].queryset = User.objects.filter(
                personal_responsable__isnull=True
            ).order_by("username") | User.objects.filter(pk=self.instance.usuario_fk_id)


class UsuarioCreacionForm(forms.Form):
    """
    Datos mínimos para crear un auth.User nuevo junto con el
    PersonalResponsable. La contraseña se genera automáticamente (no se pide
    aquí) — ver personal_service.generar_password_temporal().
    """
    username = forms.CharField(
        max_length=150,
        label="Usuario (para iniciar sesión)",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    email = forms.EmailField(
        required=False,
        label="Correo electrónico",
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )
    first_name = forms.CharField(
        required=False, max_length=150, label="Nombre",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    last_name = forms.CharField(
        required=False, max_length=150, label="Apellido",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Ya existe un usuario con ese nombre.")
        return username


class UsuarioForm(forms.ModelForm):
    """Edición de los datos del auth.User asociado (sin contraseña)."""
    class Meta:
        model = User
        fields = ["username", "email", "first_name", "last_name", "is_active", "groups"]
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "groups": forms.SelectMultiple(attrs={"class": "form-control", "size": "8"}),
        }


class AsignarRolForm(forms.Form):
    grupos = forms.ModelMultipleChoiceField(
        queryset=Group.objects.all().order_by("name"),
        required=False,
        label="Roles asignados",
        widget=forms.CheckboxSelectMultiple(),
    )


class GrupoForm(forms.Form):
    """
    Crear/editar un Group de Django. auth.Group no tiene campo de
    descripción, así que este formulario solo maneja el nombre — la
    "descripción" que pide el flujo de UI queda como posible mejora futura
    (requeriría un modelo nuevo, fuera de alcance de esta parte).
    """
    nombre = forms.CharField(
        max_length=150,
        label="Nombre del rol",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )

    def __init__(self, *args, grupo_actual=None, **kwargs):
        self.grupo_actual = grupo_actual
        super().__init__(*args, **kwargs)

    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        qs = Group.objects.filter(name=nombre)
        if self.grupo_actual:
            qs = qs.exclude(pk=self.grupo_actual.pk)
        if qs.exists():
            raise forms.ValidationError("Ya existe un rol con ese nombre.")
        return nombre

from django.contrib.auth.views import LoginView
from django.core.cache import cache

INTENTOS_MAX = 5
BLOQUEO_SEGUNDOS = 900  # 15 minutos


def _clave_intentos(username):
    return f'login_fail_{username.lower().strip()}'


class LoginConBloqueo(LoginView):
    template_name = 'agregados/login.html'

    def dispatch(self, request, *args, **kwargs):
        if request.method == 'POST':
            username = request.POST.get('username', '').strip()
            if username and cache.get(_clave_intentos(username), 0) >= INTENTOS_MAX:
                form = self.get_form()
                ctx = self.get_context_data(form=form)
                ctx.update({'bloqueado': True, 'minutos_bloqueo': BLOQUEO_SEGUNDOS // 60})
                return self.render_to_response(ctx)
        return super().dispatch(request, *args, **kwargs)

    def form_invalid(self, form):
        username = form.data.get('username', '').strip()
        if username:
            clave = _clave_intentos(username)
            intentos = cache.get(clave, 0) + 1
            cache.set(clave, intentos, BLOQUEO_SEGUNDOS)
            if intentos >= INTENTOS_MAX:
                ctx = self.get_context_data(form=form)
                ctx.update({'bloqueado': True, 'minutos_bloqueo': BLOQUEO_SEGUNDOS // 60})
                return self.render_to_response(ctx)
        return super().form_invalid(form)

    def form_valid(self, form):
        username = form.cleaned_data.get('username', '').strip()
        cache.delete(_clave_intentos(username))
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        username = self.request.POST.get('username', '').strip()
        if username:
            intentos = cache.get(_clave_intentos(username), 0)
            ctx['intentos_fallidos'] = intentos
            ctx['intentos_restantes'] = max(0, INTENTOS_MAX - intentos)
            ctx['intentos_max'] = INTENTOS_MAX
        return ctx

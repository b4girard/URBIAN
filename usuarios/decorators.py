from functools import wraps

from django.shortcuts import redirect

from .models import Administrador, Prestador, Sindico, Usuario


def _usuario_da_sessao(request):
    usuario_id = request.session.get("usuario_id")
    if not usuario_id:
        return None
    usuario = Usuario.objects.filter(id_usuario=usuario_id).first()
    if usuario is None or usuario.excluido or not usuario.ativo:
        return None
    return usuario


def login_required_usuario(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        usuario = _usuario_da_sessao(request)
        if usuario is None:
            request.session.flush()
            return redirect("login")

        request.usuario_logado = usuario
        return view_func(request, *args, **kwargs)

    return wrapper


def admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        usuario = _usuario_da_sessao(request)
        if usuario is None:
            request.session.flush()
            return redirect("login")

        if not Administrador.objects.filter(usuario=usuario).exists():
            return redirect("home")

        request.usuario_logado = usuario
        return view_func(request, *args, **kwargs)

    return wrapper


def sindico_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        usuario = _usuario_da_sessao(request)
        if usuario is None:
            request.session.flush()
            return redirect("login")

        sindico = Sindico.objects.filter(usuario=usuario).first()
        if sindico is None:
            return redirect("home")

        request.usuario_logado = usuario
        request.sindico_logado = sindico
        return view_func(request, *args, **kwargs)

    return wrapper


def prestador_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        usuario = _usuario_da_sessao(request)
        if usuario is None:
            request.session.flush()
            return redirect("login")

        prestador = Prestador.objects.filter(usuario=usuario).first()
        if prestador is None:
            return redirect("home")

        request.usuario_logado = usuario
        request.prestador_logado = prestador
        return view_func(request, *args, **kwargs)

    return wrapper
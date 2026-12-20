import secrets
import string
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.hashers import check_password, make_password
from django.core.mail import send_mail
from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.module_loading import import_string

from condominios.forms import CondominioForm
from condominios.models import Condominio
from servicos.models import (
    Avaliacao,
    Categoria,
    ConfiguracaoAvaliacao,
    CriterioAvaliacao,
    NotaAvaliacao,
    Orcamento,
    Servico,
    SolicitacaoServico,
    garantir_criterios_padrao,
)

from .decorators import admin_required, login_required_usuario
from .forms import (
    AlterarSenhaForm,
    CadastroForm,
    EditarPerfilForm,
    EditarUsuarioForm,
    EsqueciSenhaForm,
    FotoPerfilForm,
    RedefinirSenhaForm,
)
from .models import Administrador, Prestador, Sindico, Usuario
from .tokens import gerador_token

TIPOS_FILTRO = ("administrador", "sindico", "prestador")


def _url_aba_admin(aba):
    return f"{reverse('portal_adm')}?aba={aba}"


def _apagar_arquivo(campo_arquivo):
    if campo_arquivo and campo_arquivo.name:
        campo_arquivo.storage.delete(campo_arquivo.name)


def _url_perfil(usuario):
    portal = usuario.portal
    if portal is None or portal["template"] is None:
        return reverse("home")
    return f"{reverse(portal['url'])}?aba=perfil"


def _voltar_para_perfil(usuario):
    return redirect(_url_perfil(usuario))


def _render_perfil(request, usuario, extra):
    portal = usuario.portal
    if portal is None or portal["template"] is None:
        return redirect("home")
    contexto = import_string(portal["contexto"])(usuario, "perfil")
    contexto.update(extra)
    contexto["url_voltar"] = _url_perfil(usuario)
    return render(request, portal["template"], contexto)


def home_view(request):
    usuario_id = request.session.get("usuario_id")
    usuario = Usuario.objects.filter(id_usuario=usuario_id).first() if usuario_id else None
    return render(request, "home.html", {"usuario": usuario})


def login_view(request):
    erro = None

    if request.method == "POST":
        email = request.POST.get("email")
        senha = request.POST.get("senha")

        usuario = Usuario.objects.filter(e_mail=email).first()

        credenciais_ok = (
            usuario is not None
            and usuario.ativo
            and not usuario.excluido
            and check_password(senha, usuario.senha)
        )

        if credenciais_ok:
            request.session["usuario_id"] = usuario.id_usuario

            if Administrador.objects.filter(usuario=usuario).exists():
                return redirect("portal_adm")
            if Sindico.objects.filter(usuario=usuario).exists():
                return redirect("portal_sindico")
            if Prestador.objects.filter(usuario=usuario).exists():
                return redirect("portal_prestador")
            return redirect("home")

        erro = "E-mail ou senha inválidos."

    return render(request, "registration/login.html", {"erro": erro})


def logout_view(request):
    request.session.flush()
    return redirect("home")


def contexto_admin(usuario, aba_ativa="destaques", tipo_filtro="todos", mandato_filtro="todos"):
    if tipo_filtro not in TIPOS_FILTRO:
        tipo_filtro = "todos"

    usuarios_lista = [
        {"usuario": u, "tipo": u.tipo_rotulo}
        for u in Usuario.objects.filter(excluido=False).order_by("nome")
        if tipo_filtro == "todos" or u.tipo == tipo_filtro
    ]

    todos_condominios = list(Condominio.objects.select_related("sindico__usuario").order_by("nome"))
    mandato_contagem = {
        "vencidos": sum(1 for c in todos_condominios if c.mandato_vencido),
        "vencendo": sum(1 for c in todos_condominios if c.mandato_vencendo),
    }

    if mandato_filtro == "vencidos":
        condominios_lista = [c for c in todos_condominios if c.mandato_vencido]
    elif mandato_filtro == "vencendo":
        condominios_lista = [c for c in todos_condominios if c.mandato_vencendo]
    else:
        mandato_filtro = "todos"
        condominios_lista = todos_condominios

    arquivo_lista = [
        {"usuario": u, "tipo": u.tipo_rotulo}
        for u in (Usuario.objects.filter(excluido=True)
                  .select_related("excluido_por")
                  .order_by("-data_exclusao"))
    ]

    destaques = {
        "total_usuarios": Usuario.objects.filter(excluido=False).count(),
        "total_condominios": Condominio.objects.count(),
        "usuarios_ativos": Usuario.objects.filter(excluido=False, ativo=True).count(),
        "usuarios_inativos": Usuario.objects.filter(excluido=False, ativo=False).count(),
        "total_sindicos": Sindico.objects.filter(usuario__excluido=False).count(),
        "total_prestadores": Prestador.objects.filter(usuario__excluido=False).count(),
        "total_administradores": Administrador.objects.filter(usuario__excluido=False).count(),
    }

    garantir_criterios_padrao()
    criterios_avaliacao = CriterioAvaliacao.objects.annotate(total_notas=Count("notas"))
    avaliacoes_lista = (Avaliacao.objects
                        .select_related("servico__orcamento__prestador__usuario",
                                        "servico__orcamento__solicitacao__condominio")
                        .prefetch_related("notas__criterio", "fotos")
                        .order_by("-data_avaliacao"))

    return {
        "usuario": usuario,
        "form": CadastroForm(),
        "condominio_form": CondominioForm(),
        "usuarios_lista": usuarios_lista,
        "condominios_lista": condominios_lista,
        "destaques": destaques,
        "aba_ativa": aba_ativa,
        "criterios_avaliacao": criterios_avaliacao,
        "avaliacoes_lista": avaliacoes_lista,
        "config_avaliacao": ConfiguracaoAvaliacao.obter(),
        "categorias_admin": Categoria.objects.order_by("nome"),
        "tipo_filtro": tipo_filtro,
        "arquivo_lista": arquivo_lista,
        "mandato_filtro": mandato_filtro,
        "mandato_contagem": mandato_contagem,
        "sugestao_mandato_fim": (timezone.localdate() + timedelta(days=365)).isoformat(),
    }


@admin_required
def portal_adm_dashboard_view(request):
    contexto = contexto_admin(
        request.usuario_logado,
        request.GET.get("aba", "destaques"),
        request.GET.get("tipo", "todos"),
        request.GET.get("mandato", "todos"),
    )
    return render(request, "portal/adm/dashboard.html", contexto)


@admin_required
def usuario_detalhe_view(request, usuario_id):
    usuario_perfil = get_object_or_404(Usuario, id_usuario=usuario_id)

    contexto = contexto_admin(request.usuario_logado, "lista")
    contexto["usuario_perfil"] = usuario_perfil
    contexto["tipo_perfil"] = usuario_perfil.tipo

    if usuario_perfil.tipo == "sindico":
        sindico = usuario_perfil.sindico
        contexto["condominios_perfil"] = Condominio.objects.filter(sindico=sindico).order_by("nome")
        contexto["total_solicitacoes"] = SolicitacaoServico.objects.filter(
            condominio__sindico=sindico).count()
        contexto["total_servicos"] = Servico.objects.filter(
            orcamento__solicitacao__condominio__sindico=sindico).count()

    elif usuario_perfil.tipo == "prestador":
        prestador = usuario_perfil.prestador

        orcamentos = Orcamento.objects.filter(prestador=prestador)
        aceitos = orcamentos.filter(status=Orcamento.Status.ACEITO).count()
        recusados = orcamentos.filter(status=Orcamento.Status.RECUSADO).count()
        respondidos = aceitos + recusados

        servicos = Servico.objects.filter(orcamento__prestador=prestador)
        notas = NotaAvaliacao.objects.filter(avaliacao__servico__orcamento__prestador=prestador)
        media_geral = notas.aggregate(m=Avg("nota"))["m"]

        competencias = [
            {
                "nome": c["criterio__nome"],
                "media": round(c["media"], 1),
                "total": c["total"],
                "percentual": round(c["media"] / 5 * 100),
            }
            for c in (notas.values("criterio__nome", "criterio__ordem")
                      .annotate(media=Avg("nota"), total=Count("id_nota"))
                      .order_by("criterio__ordem", "criterio__nome"))
        ]

        contexto["resumo"] = {
            "servicos_concluidos": servicos.filter(status=Servico.Status.CONCLUIDO).count(),
            "servicos_andamento": servicos.filter(
                status__in=[Servico.Status.EM_ANDAMENTO, Servico.Status.AGUARDANDO]
            ).count(),
            "orcamentos_total": orcamentos.count(),
            "orcamentos_aceitos": aceitos,
            "orcamentos_recusados": recusados,
            "orcamentos_pendentes": orcamentos.filter(status=Orcamento.Status.ENVIADO).count(),
            "taxa_aceitacao": round(aceitos / respondidos * 100) if respondidos else None,
            "media_geral": round(media_geral, 1) if media_geral else None,
        }
        contexto["competencias"] = competencias
        contexto["avaliacoes_perfil"] = (
            Avaliacao.objects
            .filter(servico__orcamento__prestador=prestador)
            .select_related("servico__orcamento__solicitacao__condominio")
            .prefetch_related("notas__criterio", "fotos")
            .order_by("-data_avaliacao")
        )

    return render(request, "portal/adm/dashboard.html", contexto)


@admin_required
def cadastro_usuario_view(request):
    if request.method == "POST":
        form = CadastroForm(request.POST)

        if form.is_valid():
            usuario = form.save(commit=False)

            senha_provisoria = "".join(
                secrets.choice(string.ascii_letters + string.digits) for _ in range(10)
            )
            usuario.senha = make_password(senha_provisoria)
            usuario.save()

            tipo_usuario = form.cleaned_data["tipo_usuario"]

            if tipo_usuario == "administrador":
                Administrador.objects.create(usuario=usuario)
            elif tipo_usuario == "prestador":
                Prestador.objects.create(
                    usuario=usuario,
                    regiao_atuacao=form.cleaned_data["regiao_atuacao"],
                )
            elif tipo_usuario == "sindico":
                Sindico.objects.create(usuario=usuario)

            send_mail(
                subject="Bem-vindo(a) ao Urbian",
                message=(
                    f"Olá, {usuario.nome}!\n\n"
                    f"Sua conta no Urbian foi criada.\n\n"
                    f"E-mail: {usuario.e_mail}\n"
                    f"Senha provisória: {senha_provisoria}\n\n"
                    f"Recomendamos alterar essa senha assim que possível."
                ),
                from_email=None,
                recipient_list=[usuario.e_mail],
            )

            messages.success(
                request,
                "Usuário cadastrado com sucesso! Um e-mail com a senha provisória foi enviado.",
            )
            return redirect("cadastro_usuario")

        messages.error(request, "Não foi possível cadastrar. Confira os campos.")
    else:
        form = CadastroForm()

    contexto = contexto_admin(request.usuario_logado, "cadastro_usuario")
    contexto["form"] = form
    return render(request, "portal/adm/dashboard.html", contexto)


@admin_required
def editar_usuario_view(request, usuario_id):
    usuario_editado = get_object_or_404(Usuario, id_usuario=usuario_id)
    prestador = Prestador.objects.filter(usuario=usuario_editado).first()

    if request.method == "POST":
        usuario_form = EditarUsuarioForm(request.POST, instance=usuario_editado)
        if usuario_form.is_valid():
            usuario_form.save()

            if prestador:
                prestador.regiao_atuacao = usuario_form.cleaned_data["regiao_atuacao"]
                prestador.save()

            messages.success(request, "Usuário atualizado com sucesso!")
            return redirect(_url_aba_admin("lista"))

        messages.error(request, "Não foi possível salvar as alterações. Confira os campos.")
    else:
        dados_iniciais = {"regiao_atuacao": prestador.regiao_atuacao} if prestador else {}
        usuario_form = EditarUsuarioForm(instance=usuario_editado, initial=dados_iniciais)

    contexto = contexto_admin(request.usuario_logado, "lista")
    contexto.update({
        "usuario_form": usuario_form,
        "usuario_editado": usuario_editado,
        "tipo_editado": usuario_editado.tipo,
        "editando_usuario": True,
    })
    return render(request, "portal/adm/dashboard.html", contexto)


@admin_required
def alternar_status_usuario_view(request, usuario_id):
    if request.method == "POST":
        usuario = get_object_or_404(Usuario, id_usuario=usuario_id)
        if usuario.id_usuario == request.usuario_logado.id_usuario:
            messages.error(request, "Você não pode desativar a própria conta.")
        else:
            usuario.ativo = not usuario.ativo
            usuario.save()
    return redirect(_url_aba_admin("lista"))


@admin_required
def excluir_usuario_view(request, usuario_id):
    if request.method == "POST":
        if request.usuario_logado.id_usuario == usuario_id:
            messages.error(request, "Você não pode excluir a própria conta.")
        else:
            usuario = get_object_or_404(Usuario, id_usuario=usuario_id)
            if Condominio.objects.filter(sindico__usuario=usuario).exists():
                messages.error(
                    request,
                    "Este síndico ainda tem condomínios vinculados. "
                    "Passe os condomínios para outro síndico antes de excluir.",
                )
            else:
                usuario.excluido = True
                usuario.data_exclusao = timezone.now()
                usuario.excluido_por = request.usuario_logado
                usuario.save()
                messages.success(request, "Usuário movido para o arquivo morto.")
    return redirect(_url_aba_admin("lista"))


@admin_required
def restaurar_usuario_view(request, usuario_id):
    if request.method == "POST":
        usuario = get_object_or_404(Usuario, pk=usuario_id)
        usuario.excluido = False
        usuario.data_exclusao = None
        usuario.excluido_por = None
        usuario.save()
        messages.success(request, "Usuário restaurado com sucesso.")
    return redirect(_url_aba_admin("arquivo_morto"))


@login_required_usuario
def editar_perfil_view(request):
    usuario = request.usuario_logado

    if request.method == "POST":
        perfil_form = EditarPerfilForm(request.POST, instance=usuario)
        if perfil_form.is_valid():
            perfil_form.save()
            messages.success(request, "Perfil atualizado com sucesso!")
            return _voltar_para_perfil(usuario)
        messages.error(request, "Não foi possível salvar as alterações. Confira os campos.")
    else:
        perfil_form = EditarPerfilForm(instance=usuario)

    return _render_perfil(request, usuario, {"perfil_form": perfil_form, "editando_perfil": True})


@login_required_usuario
def alterar_senha_view(request):
    usuario = request.usuario_logado

    if request.method == "POST":
        senha_form = AlterarSenhaForm(request.POST, usuario=usuario)
        if senha_form.is_valid():
            usuario.senha = make_password(senha_form.cleaned_data["nova_senha"])
            usuario.save()
            messages.success(request, "Senha alterada com sucesso!")
            return _voltar_para_perfil(usuario)
        messages.error(request, "Não foi possível alterar a senha. Confira os campos.")
    else:
        senha_form = AlterarSenhaForm(usuario=usuario)

    return _render_perfil(request, usuario, {"senha_form": senha_form, "editando_senha": True})


def esqueci_senha_view(request):
    if request.method == "POST":
        form = EsqueciSenhaForm(request.POST)
        if form.is_valid():
            usuario = Usuario.objects.filter(e_mail=form.cleaned_data["email"], excluido=False).first()

            if usuario:
                uid = urlsafe_base64_encode(force_bytes(usuario.pk))
                token = gerador_token.make_token(usuario)
                link = request.build_absolute_uri(f"/redefinir-senha/{uid}/{token}/")

                send_mail(
                    subject="Recuperação de senha - Urbian",
                    message=(
                        f"Olá, {usuario.nome}!\n\n"
                        f"Recebemos um pedido para redefinir sua senha.\n\n"
                        f"Clique no link abaixo para criar uma nova senha:\n{link}\n\n"
                        f"Se você não pediu isso, pode ignorar este e-mail."
                    ),
                    from_email=None,
                    recipient_list=[usuario.e_mail],
                )

            messages.success(
                request,
                "Se o e-mail existir em nosso sistema, você receberá instruções para redefinir sua senha.",
            )
            return redirect("login")
    else:
        form = EsqueciSenhaForm()

    return render(request, "registration/esqueci_senha.html", {"form": form})


def redefinir_senha_view(request, uidb64, token):
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        usuario = Usuario.objects.get(pk=uid, excluido=False)
    except (Usuario.DoesNotExist, ValueError, TypeError, OverflowError):
        usuario = None

    if usuario is None or not gerador_token.check_token(usuario, token):
        messages.error(request, "Este link de redefinição é inválido ou já expirou.")
        return redirect("login")

    if request.method == "POST":
        form = RedefinirSenhaForm(request.POST)
        if form.is_valid():
            usuario.senha = make_password(form.cleaned_data["nova_senha"])
            usuario.save()
            messages.success(request, "Senha redefinida com sucesso! Faça login com a nova senha.")
            return redirect("login")
    else:
        form = RedefinirSenhaForm()

    return render(request, "registration/redefinir_senha.html", {"form": form})


@login_required_usuario
def alterar_foto_perfil_view(request):
    usuario = request.usuario_logado

    if request.method == "POST":
        foto_antiga = usuario.foto.name if usuario.foto else None
        form = FotoPerfilForm(request.POST, request.FILES, instance=usuario)

        if form.is_valid():
            usuario = form.save(commit=False)
            usuario.save(update_fields=["foto"])
            if foto_antiga and foto_antiga != usuario.foto.name:
                usuario.foto.storage.delete(foto_antiga)
            messages.success(request, "Foto de perfil atualizada!")
        else:
            messages.error(request, " ".join(form.errors.get("foto", ["Não foi possível enviar a foto."])))

    return _voltar_para_perfil(usuario)


@login_required_usuario
def remover_foto_perfil_view(request):
    usuario = request.usuario_logado

    if request.method == "POST" and usuario.foto:
        _apagar_arquivo(usuario.foto)
        usuario.foto = None
        usuario.save(update_fields=["foto"])
        messages.success(request, "Foto de perfil removida.")

    return _voltar_para_perfil(usuario)
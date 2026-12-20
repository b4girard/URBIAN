from datetime import date

from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from servicos.forms import MAX_FOTOS_SOLICITACAO, SolicitacaoServicoForm
from servicos.models import Servico, SolicitacaoServico
from usuarios.decorators import admin_required, sindico_required
from usuarios.models import Sindico

from .forms import (
    CondominioForm,
    CondominioSindicoForm,
    FotoCarrosselCondominioForm,
    FotoPrincipalCondominioForm,
)
from .models import Condominio, FotoCondominio, filtro_mandato_vigente

MAX_FOTOS_CARROSSEL = 10


# Administrador

@admin_required
def cadastro_condominio_view(request):
    from usuarios.views import contexto_admin

    if request.method == "POST":
        form = CondominioForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Condomínio cadastrado com sucesso!")
            return redirect(f"{reverse('portal_adm')}?aba=lista_condominios")
        messages.error(request, "Não foi possível cadastrar. Confira os campos.")
    else:
        form = CondominioForm()

    contexto = contexto_admin(request.usuario_logado, "cadastro_condominio")
    contexto["condominio_form"] = form
    return render(request, "portal/adm/dashboard.html", contexto)


@admin_required
def editar_condominio_view(request, condominio_id):
    from usuarios.views import contexto_admin

    condominio = get_object_or_404(Condominio, pk=condominio_id)

    if request.method == "POST":
        form = CondominioForm(request.POST, instance=condominio)
        if form.is_valid():
            form.save()
            messages.success(request, "Condomínio atualizado com sucesso!")
            return redirect(f"{reverse('portal_adm')}?aba=lista_condominios")
        messages.error(request, "Não foi possível salvar as alterações. Confira os campos.")
    else:
        form = CondominioForm(instance=condominio)

    contexto = contexto_admin(request.usuario_logado, "lista_condominios")
    contexto.update({
        "condominio_form_editar": form,
        "condominio_editado": condominio,
        "editando_condominio": True,
    })
    return render(request, "portal/adm/dashboard.html", contexto)


@admin_required
def gerenciar_mandato_view(request, condominio_id):
    from usuarios.views import contexto_admin

    condominio = get_object_or_404(
        Condominio.objects.select_related("sindico__usuario"), pk=condominio_id
    )
    url_lista = f"{reverse('portal_adm')}?aba=lista_condominios"
    hoje = timezone.localdate()

    if request.method == "POST":
        acao = request.POST.get("acao")
        try:
            novo_fim = date.fromisoformat(request.POST.get("mandato_fim", ""))
        except ValueError:
            novo_fim = None

        if novo_fim is None or novo_fim <= hoje:
            messages.error(request, "Informe uma data de fim futura.")

        elif acao == "reeleger":
            if condominio.mandato_fim and novo_fim <= condominio.mandato_fim:
                messages.error(request, "A nova data de fim deve ser depois do fim do mandato atual.")
            else:
                condominio.mandato_inicio = condominio.mandato_fim or hoje
                condominio.mandato_fim = novo_fim
                condominio.save(update_fields=["mandato_inicio", "mandato_fim"])
                messages.success(
                    request,
                    f"{condominio.sindico.usuario.nome} foi reeleito(a) em {condominio.nome} até {novo_fim:%d/%m/%Y}."
                )
                return redirect(url_lista)

        elif acao == "trocar":
            novo_sindico = (Sindico.objects.select_related("usuario")
                            .filter(pk=request.POST.get("sindico") or 0,
                                    usuario__excluido=False, usuario__ativo=True)
                            .first())
            if novo_sindico is None:
                messages.error(request, "Escolha o novo síndico.")
            elif novo_sindico.pk == condominio.sindico_id:
                messages.error(request, "Esse já é o síndico atual. Para mantê-lo, use Reeleger.")
            else:
                condominio.sindico = novo_sindico
                condominio.mandato_inicio = hoje
                condominio.mandato_fim = novo_fim
                condominio.save(update_fields=["sindico", "mandato_inicio", "mandato_fim"])
                messages.success(
                    request,
                    f"{novo_sindico.usuario.nome} agora é síndico(a) de {condominio.nome} até {novo_fim:%d/%m/%Y}."
                )
                return redirect(url_lista)

    contexto = contexto_admin(request.usuario_logado, "mandato_condominio")
    contexto.update({
        "condominio_mandato": condominio,
        "sindicos_disponiveis": (Sindico.objects.select_related("usuario")
                                 .filter(usuario__excluido=False, usuario__ativo=True)
                                 .exclude(pk=condominio.sindico_id)
                                 .order_by("usuario__nome")),
    })
    return render(request, "portal/adm/dashboard.html", contexto)


# Síndico

def _voltar_para_condominios():
    return redirect(f"{reverse('portal_sindico')}?aba=condominios")


def _condominio_do_sindico(request, condominio_id):
    # Condomínio de outro síndico, inexistente ou com mandato vencido -> 404.
    return get_object_or_404(
        Condominio.objects.filter(filtro_mandato_vigente()),
        pk=condominio_id, sindico=request.sindico_logado,
    )


def _apagar_arquivo(campo_arquivo):
    if campo_arquivo and campo_arquivo.name:
        campo_arquivo.storage.delete(campo_arquivo.name)


@sindico_required
def sindico_foto_principal_view(request, condominio_id):
    condominio = _condominio_do_sindico(request, condominio_id)

    if request.method == "POST":
        foto_antiga = condominio.foto_principal.name if condominio.foto_principal else None
        form = FotoPrincipalCondominioForm(request.POST, request.FILES, instance=condominio)

        if form.is_valid():
            condominio = form.save(commit=False)
            condominio.save(update_fields=["foto_principal"])
            if foto_antiga and foto_antiga != condominio.foto_principal.name:
                condominio.foto_principal.storage.delete(foto_antiga)
            messages.success(request, "Foto principal atualizada!")
        else:
            messages.error(request, " ".join(form.errors.get("foto_principal", ["Não foi possível enviar a foto."])))

    return _voltar_para_condominios()


@sindico_required
def sindico_remover_foto_principal_view(request, condominio_id):
    condominio = _condominio_do_sindico(request, condominio_id)

    if request.method == "POST" and condominio.foto_principal:
        _apagar_arquivo(condominio.foto_principal)
        condominio.foto_principal = None
        condominio.save(update_fields=["foto_principal"])
        messages.success(request, "Foto principal removida.")

    return _voltar_para_condominios()


@sindico_required
def sindico_adicionar_fotos_carrossel_view(request, condominio_id):
    condominio = _condominio_do_sindico(request, condominio_id)

    if request.method != "POST":
        return _voltar_para_condominios()

    arquivos = request.FILES.getlist("imagem")
    if not arquivos:
        messages.error(request, "Escolha pelo menos uma foto.")
        return _voltar_para_condominios()

    vagas = MAX_FOTOS_CARROSSEL - condominio.fotos.count()
    if vagas <= 0:
        messages.error(request, f"O carrossel já tem o máximo de {MAX_FOTOS_CARROSSEL} fotos. Remova alguma para adicionar outra.")
        return _voltar_para_condominios()

    enviadas = 0
    erros = []
    for posicao, arquivo in enumerate(arquivos[:vagas], start=1):
        form = FotoCarrosselCondominioForm(files={"imagem": arquivo})
        if form.is_valid():
            FotoCondominio.objects.create(condominio=condominio, imagem=form.cleaned_data["imagem"])
            enviadas += 1
        else:
            erros.append(f"Foto {posicao}: " + " ".join(form.errors.get("imagem", [])))

    if len(arquivos) > vagas:
        erros.append(f"Só cabem mais {vagas} foto(s); as demais foram ignoradas.")

    if erros:
        messages.error(request, " ".join(erros))
    if enviadas:
        messages.success(request, f"{enviadas} foto(s) adicionada(s) ao carrossel.")

    return _voltar_para_condominios()


@sindico_required
def sindico_remover_foto_carrossel_view(request, condominio_id, foto_id):
    condominio = _condominio_do_sindico(request, condominio_id)
    foto = get_object_or_404(FotoCondominio, pk=foto_id, condominio=condominio)

    if request.method == "POST":
        _apagar_arquivo(foto.imagem)
        foto.delete()
        messages.success(request, "Foto removida do carrossel.")

    return _voltar_para_condominios()


@sindico_required
def portal_sindico_view(request):
    return render(request, "portal/sindico/dashboard.html",
                  contexto_portal_sindico(request.usuario_logado, request.GET.get("aba", "condominios")))


def contexto_portal_sindico(usuario, aba_ativa="condominios"):
    sindico = usuario.sindico
    todos_condominios = (Condominio.objects
                         .filter(sindico=sindico)
                         .prefetch_related("fotos")
                         .order_by("nome"))
    condominios = todos_condominios.filter(filtro_mandato_vigente())
    condominios_vencendo = [c for c in condominios if c.mandato_vencendo]
    condominios_vencidos = [c for c in todos_condominios if c.mandato_vencido]

    solicitacoes = (SolicitacaoServico.objects
                    .filter(condominio__sindico=sindico)
                    .select_related("condominio", "categoria", "prestador_destino__usuario")
                    .prefetch_related("fotos")
                    .annotate(
                        total_orcamentos=Count("orcamentos", distinct=True),
                        orcamentos_pendentes=Count("orcamentos", filter=Q(orcamentos__status="enviado"),
                                                   distinct=True),
                    ))
    servicos = (Servico.objects
                .filter(orcamento__solicitacao__condominio__sindico=sindico)
                .select_related("orcamento__solicitacao__condominio", "orcamento__prestador__usuario", "avaliacao")
                .order_by("-data_inicio"))
    return {
        "usuario": usuario,
        "condominios": condominios,
        "condominios_vencendo": condominios_vencendo,
        "condominios_vencidos": condominios_vencidos,
        "max_fotos_carrossel": MAX_FOTOS_CARROSSEL,
        "aba_ativa": aba_ativa,
        "solicitacoes": solicitacoes,
        "solicitacao_form": SolicitacaoServicoForm(sindico=sindico),
        "max_fotos_solicitacao": MAX_FOTOS_SOLICITACAO,
        "servicos": servicos,
    }


@sindico_required
def sindico_editar_condominio_view(request, condominio_id):
    # Só o síndico dono do condomínio, com mandato vigente, consegue abrir
    condominio = get_object_or_404(
        Condominio.objects.filter(filtro_mandato_vigente()),
        pk=condominio_id, sindico=request.sindico_logado,
    )

    if request.method == "POST":
        form = CondominioSindicoForm(request.POST, instance=condominio)
        if form.is_valid():
            form.save()
            messages.success(request, "Dados do condomínio atualizados!")
            return redirect(f"{reverse('portal_sindico')}?aba=condominios")
        messages.error(request, "Não foi possível salvar. Confira os campos.")
    else:
        form = CondominioSindicoForm(instance=condominio)

    contexto = contexto_portal_sindico(request.usuario_logado, "editar_condominio")
    contexto.update({
        "condominio_form_editar": form,
        "condominio_editado": condominio,
    })
    return render(request, "portal/sindico/dashboard.html", contexto)
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.module_loading import import_string

from condominios.models import filtro_mandato_vigente
from condominios.views import contexto_portal_sindico
from usuarios.decorators import admin_required, prestador_required, sindico_required
from usuarios.models import Prestador

from .busca import categorias_ativas, prestadores_ranqueados, regioes_disponiveis
from .forms import (
    AvaliacaoForm,
    CategoriasPrestadorForm,
    OrcamentoForm,
    SolicitacaoServicoForm,
    validar_fotos_avaliacao,
    validar_fotos_solicitacao,
)
from .models import (
    Avaliacao,
    Categoria,
    CategoriaPrestador,
    ConfiguracaoAvaliacao,
    CriterioAvaliacao,
    Favorito,
    FotoAvaliacao,
    FotoSolicitacao,
    Orcamento,
    Servico,
    SolicitacaoServico,
    garantir_criterios_padrao,
)

# Admin

@admin_required
def modelo_avaliacao_view(request):
    url = f"{reverse('portal_adm')}?aba=modelo_avaliacao"

    if request.method != "POST":
        return redirect(url)

    acao = request.POST.get("acao")

    if acao == "config":
        config = ConfiguracaoAvaliacao.obter()
        config.pedir_comentario = "pedir_comentario" in request.POST
        config.permitir_fotos = "permitir_fotos" in request.POST
        config.save()
        messages.success(
            request,
            "Configuração do formulário salva. Vale para todos os síndicos."
        )

    elif acao in ("criar", "editar"):
        nome = request.POST.get("nome", "").strip()[:60]

        try:
            ordem = max(int(request.POST.get("ordem") or 0), 0)
        except ValueError:
            ordem = 0

        if not nome:
            messages.error(request, "Informe o nome do critério.")

        elif acao == "criar":
            if CriterioAvaliacao.objects.filter(nome__iexact=nome).exists():
                messages.error(request, "Já existe um critério com esse nome.")
            else:
                CriterioAvaliacao.objects.create(nome=nome, ordem=ordem)
                messages.success(request, f"Critério {nome} adicionado ao formulário.")

        else:
            criterio = get_object_or_404(
                CriterioAvaliacao,
                pk=request.POST.get("criterio_id")
            )

            if CriterioAvaliacao.objects.filter(
                nome__iexact=nome
            ).exclude(pk=criterio.pk).exists():
                messages.error(request, "Já existe um critério com esse nome.")
            else:
                criterio.nome = nome
                criterio.ordem = ordem
                criterio.save(update_fields=["nome", "ordem"])
                messages.success(request, "Critério atualizado.")

    elif acao == "alternar":
        criterio = get_object_or_404(
            CriterioAvaliacao,
            pk=request.POST.get("criterio_id")
        )
        criterio.ativo = not criterio.ativo
        criterio.save(update_fields=["ativo"])

        messages.success(
            request,
            f"Critério {criterio.nome} {'ativado' if criterio.ativo else 'desativado'}."
        )

    else:
        messages.error(request, "Ação inválida.")

    return redirect(url)

@admin_required
def categorias_admin_view(request):
    if request.method == "POST":
        acao = request.POST.get("acao")

        if acao == "criar":
            nome = request.POST.get("nome", "").strip()
            if not nome:
                messages.error(request, "Informe o nome da categoria.")
            elif Categoria.objects.filter(nome__iexact=nome).exists():
                messages.error(request, "Essa categoria já existe.")
            else:
                Categoria.objects.create(nome=nome, ativa=True)
                messages.success(request, f"Categoria {nome} cadastrada.")

        elif acao == "alternar":
            categoria = get_object_or_404(Categoria, pk=request.POST.get("categoria_id"))
            categoria.ativa = not categoria.ativa
            categoria.save(update_fields=["ativa"])
            estado = "ativada" if categoria.ativa else "desativada"
            messages.success(request, f"Categoria {categoria.nome} {estado}.")

    return redirect(f"{reverse('portal_adm')}?aba=categorias")


# Síndico

@sindico_required
def criar_solicitacao_view(request):
    if request.method != "POST":
        return redirect(f"{reverse('portal_sindico')}?aba=nova_solicitacao")

    # Se veio do perfil de um prestador, a solicitação é só para ele
    prestador_destino = None
    destino_id = request.POST.get("prestador_destino", "")
    if destino_id.isdigit():
        prestador_destino = (Prestador.objects
                             .select_related("usuario")
                             .filter(pk=destino_id, usuario__excluido=False, usuario__ativo=True)
                             .first())

    form = SolicitacaoServicoForm(
        request.POST,
        sindico=request.sindico_logado,
        prestador_destino=prestador_destino,
    )

    arquivos = request.FILES.getlist("fotos")
    erros_fotos = validar_fotos_solicitacao(arquivos)

    if form.is_valid():
        condominio = form.cleaned_data.get("condominio")
        if condominio and condominio.mandato_vencido:
            form.add_error(
                "condominio",
                "O mandato neste condomínio está vencido. Procure o administrador.",
            )

    if form.is_valid() and not erros_fotos:
        with transaction.atomic():
            solicitacao = form.save()

            for arquivo in arquivos:
                FotoSolicitacao.objects.create(
                    solicitacao=solicitacao,
                    imagem=arquivo
                )

        if prestador_destino:
            messages.success(request, f"Solicitação enviada para {prestador_destino.usuario.nome}!")
        else:
            messages.success(request, "Solicitação criada com sucesso!")
        return redirect(f"{reverse('portal_sindico')}?aba=solicitacoes")

    messages.error(
        request,
        "Não foi possível criar a solicitação. Confira os campos."
    )

    contexto = contexto_portal_sindico(
        request.usuario_logado,
        "nova_solicitacao"
    )

    contexto["solicitacao_form"] = form
    contexto["erros_fotos"] = erros_fotos
    contexto["prestador_destino"] = prestador_destino

    return render(request, "portal/sindico/dashboard.html", contexto)

@sindico_required
def solicitar_a_prestador_view(request, prestador_id):
    prestador = get_object_or_404(
        Prestador.objects.select_related("usuario"),
        pk=prestador_id,
        usuario__excluido=False,
        usuario__ativo=True,
    )

    if not prestador.categorias.exists():
        messages.error(request, "Este prestador ainda não informou as categorias em que atua.")
        return redirect("sindico_perfil_prestador", prestador_id=prestador.pk)

    contexto = contexto_portal_sindico(request.usuario_logado, "nova_solicitacao")
    contexto["prestador_destino"] = prestador
    contexto["solicitacao_form"] = SolicitacaoServicoForm(
        sindico=request.sindico_logado,
        prestador_destino=prestador,
    )

    return render(request, "portal/sindico/dashboard.html", contexto)

@sindico_required
def detalhe_solicitacao_view(request, solicitacao_id):
    solicitacao = get_object_or_404(
        SolicitacaoServico.objects
        .select_related("condominio", "categoria")
        .prefetch_related("fotos", "orcamentos__prestador__usuario"),
        pk=solicitacao_id,
        condominio__sindico=request.sindico_logado,
    )

    contexto = contexto_portal_sindico(
        request.usuario_logado,
        "solicitacoes"
    )

    contexto["solicitacao_detalhe"] = solicitacao

    return render(request, "portal/sindico/dashboard.html", contexto)


@sindico_required
def responder_orcamento_view(request, orcamento_id):
    orcamento = get_object_or_404(
        Orcamento.objects.select_related("solicitacao"),
        pk=orcamento_id,
        solicitacao__condominio__sindico=request.sindico_logado,
    )

    solicitacao = orcamento.solicitacao
    url_detalhe = reverse(
        "sindico_detalhe_solicitacao",
        args=[solicitacao.pk]
    )

    if request.method != "POST":
        return redirect(url_detalhe)

    if (
        solicitacao.status != SolicitacaoServico.Status.ABERTA
        or orcamento.status != Orcamento.Status.ENVIADO
    ):
        messages.error(
            request,
            "Este orçamento não pode mais ser respondido."
        )
        return redirect(url_detalhe)

    acao = request.POST.get("acao")

    if acao == "aceitar":
        with transaction.atomic():
            orcamento.status = Orcamento.Status.ACEITO
            orcamento.save(update_fields=["status"])

            solicitacao.orcamentos.exclude(pk=orcamento.pk).filter(
                status=Orcamento.Status.ENVIADO
            ).update(status=Orcamento.Status.RECUSADO)

            Servico.objects.create(orcamento=orcamento)

            solicitacao.status = SolicitacaoServico.Status.EM_ANDAMENTO
            solicitacao.save(update_fields=["status"])

        messages.success(
            request,
            "Orçamento aceito! O serviço foi iniciado."
        )

    elif acao == "recusar":
        orcamento.status = Orcamento.Status.RECUSADO
        orcamento.save(update_fields=["status"])

        messages.success(request, "Orçamento recusado.")

    else:
        messages.error(request, "Ação inválida.")

    return redirect(url_detalhe)


@sindico_required
def avaliar_servico_view(request, servico_id):
    url_servicos = f"{reverse('portal_sindico')}?aba=servicos"

    servico = get_object_or_404(
        Servico.objects.select_related(
            "orcamento__solicitacao__condominio",
            "orcamento__prestador__usuario"
        ),
        pk=servico_id,
        orcamento__solicitacao__condominio__sindico=request.sindico_logado,
    )

    if (
        servico.status != Servico.Status.CONCLUIDO
        or Avaliacao.objects.filter(servico=servico).exists()
    ):
        messages.error(
            request,
            "Este serviço não pode ser avaliado (não foi concluído ou já foi avaliado)."
        )
        return redirect(url_servicos)

    garantir_criterios_padrao()
    erros_fotos = []

    if request.method == "POST":
        form = AvaliacaoForm(request.POST)

        arquivos = (
            request.FILES.getlist("fotos")
            if form.permite_fotos else []
        )

        erros_fotos = validar_fotos_avaliacao(arquivos)

        if form.criterios and form.is_valid() and not erros_fotos:
            with transaction.atomic():
                avaliacao = form.save(servico)

                for arquivo in arquivos:
                    FotoAvaliacao.objects.create(
                        avaliacao=avaliacao,
                        imagem=arquivo
                    )

            messages.success(request, "Avaliação enviada. Obrigada!")
            return redirect(url_servicos)

        messages.error(
            request,
            "Não foi possível enviar a avaliação. Confira os campos."
        )

    else:
        form = AvaliacaoForm()

    contexto = contexto_portal_sindico(
        request.usuario_logado,
        "servicos"
    )

    contexto["servico_avaliar"] = servico
    contexto["avaliacao_form"] = form
    contexto["erros_fotos"] = erros_fotos

    return render(request, "portal/sindico/dashboard.html", contexto)



@sindico_required
def pesquisar_prestadores_view(request):
    q = request.GET.get("q", "").strip()
    categoria_id = request.GET.get("categoria", "").strip()
    regiao = request.GET.get("regiao", "").strip()

    filtrando = bool(q or categoria_id or regiao)

    prestadores = prestadores_ranqueados(q, categoria_id, regiao)

    # Sem filtro: mostra só os melhores. Com filtro: mostra o resultado da busca.
    prestadores = prestadores[:30] if filtrando else prestadores[:6]

    contexto = contexto_portal_sindico(request.usuario_logado, "prestadores")
    contexto.update({
        "prestadores_lista": list(prestadores),
        "destaques": not filtrando,
        "filtros": {"q": q, "categoria": categoria_id, "regiao": regiao},
        "categorias_filtro": categorias_ativas(),
        "regioes_filtro": regioes_disponiveis(),
    })

    return render(request, "portal/sindico/dashboard.html", contexto)


@sindico_required
def perfil_prestador_view(request, prestador_id):
    prestador = get_object_or_404(
        Prestador.objects.select_related("usuario").prefetch_related("categorias__categoria"),
        pk=prestador_id,
        usuario__excluido=False,
        usuario__ativo=True,
    )

    origem = request.GET.get("de")
    servico_origem = request.GET.get("servico", "")
    if origem == "favoritos":
        url_voltar, rotulo_voltar = reverse("sindico_favoritos"), "os favoritos"
    elif origem == "chat" and servico_origem.isdigit():
        url_voltar, rotulo_voltar = reverse("chat_conversa", args=[int(servico_origem)]), "a conversa"
    else:
        url_voltar, rotulo_voltar = reverse("sindico_prestadores"), "a pesquisa"

    contexto = contexto_portal_sindico(request.usuario_logado, "prestadores")
    contexto.update({
        "url_voltar_prestador": url_voltar,
        "rotulo_voltar_prestador": rotulo_voltar,
        "prestador_perfil": prestador,
        "servicos_concluidos": Servico.objects.filter(
            orcamento__prestador=prestador,
            status=Servico.Status.CONCLUIDO,
        ).count(),
        "e_favorito": Favorito.objects.filter(
            sindico=request.sindico_logado,
            prestador=prestador,
        ).exists(),
    })

    return render(request, "portal/sindico/dashboard.html", contexto)


@sindico_required
def alternar_favorito_view(request, prestador_id):
    destino = request.POST.get("next", "")

    if not url_has_allowed_host_and_scheme(
        destino,
        allowed_hosts={request.get_host()}
    ):
        destino = reverse("sindico_prestadores")

    if request.method != "POST":
        return redirect(destino)

    prestador = get_object_or_404(
        Prestador,
        pk=prestador_id
    )

    favorito = Favorito.objects.filter(
        sindico=request.sindico_logado,
        prestador=prestador
    )

    if favorito.exists():
        favorito.delete()
        messages.success(
            request,
            "Prestador removido dos favoritos."
        )
    else:
        Favorito.objects.create(
            sindico=request.sindico_logado,
            prestador=prestador
        )
        messages.success(
            request,
            "Prestador adicionado aos favoritos."
        )

    return redirect(destino)


# Prestador

def _solicitacoes_abertas_do_prestador(prestador):
    return SolicitacaoServico.objects.filter(
        Q(prestador_destino__isnull=True, categoria__prestadores__prestador=prestador)
        | Q(prestador_destino=prestador),
        filtro_mandato_vigente("condominio__"),
        status=SolicitacaoServico.Status.ABERTA,
    )


def contexto_portal_prestador(usuario, aba_ativa="solicitacoes"):
    prestador = usuario.prestador

    categorias_prestador = Categoria.objects.filter(
        prestadores__prestador=prestador
    )

    solicitacoes = (
        _solicitacoes_abertas_do_prestador(prestador)
        .select_related("condominio", "categoria")
        .prefetch_related("fotos")
        .distinct()
    )

    meus_orcamentos = (
        Orcamento.objects
        .filter(prestador=prestador)
        .select_related(
            "solicitacao__condominio",
            "solicitacao__categoria"
        )
    )

    meus_servicos = (
        Servico.objects
        .filter(orcamento__prestador=prestador)
        .select_related(
            "orcamento__solicitacao__condominio",
            "orcamento__solicitacao__categoria"
        )
        .order_by("-data_inicio")
    )

    return {
        "usuario": usuario,
        "aba_ativa": aba_ativa,
        "solicitacoes": solicitacoes,
        "categorias_prestador": categorias_prestador,
        "categorias_form": CategoriasPrestadorForm(
            initial={"categorias": list(categorias_prestador)}
        ),
        "meus_orcamentos": meus_orcamentos,
        "ids_orcados": {
            o.solicitacao_id for o in meus_orcamentos
        },
        "orcamento_form": OrcamentoForm(),
        "meus_servicos": meus_servicos,
    }


@prestador_required
def portal_prestador_view(request):
    return render(
        request,
        "portal/prestador/dashboard.html",
        contexto_portal_prestador(
            request.usuario_logado,
            request.GET.get("aba", "solicitacoes")
        )
    )


@prestador_required
def atualizar_categorias_view(request):
    url_categorias = f"{reverse('portal_prestador')}?aba=categorias"

    if request.method != "POST":
        return redirect(url_categorias)

    prestador = request.prestador_logado
    form = CategoriasPrestadorForm(request.POST)

    if form.is_valid():
        escolhidas = form.cleaned_data["categorias"]

        with transaction.atomic():
            CategoriaPrestador.objects.filter(
                prestador=prestador
            ).exclude(
                categoria__in=escolhidas
            ).delete()

            for categoria in escolhidas:
                CategoriaPrestador.objects.get_or_create(
                    prestador=prestador,
                    categoria=categoria
                )

        messages.success(request, "Categorias atualizadas!")
        return redirect(url_categorias)

    messages.error(
        request,
        "Não foi possível salvar. Confira os campos."
    )

    contexto = contexto_portal_prestador(
        request.usuario_logado,
        "categorias"
    )

    contexto["categorias_form"] = form

    return render(
        request,
        "portal/prestador/dashboard.html",
        contexto
    )


@prestador_required
def detalhe_solicitacao_prestador_view(request, solicitacao_id):
    prestador = request.prestador_logado

    solicitacao = get_object_or_404(
        SolicitacaoServico.objects
        .select_related("condominio", "categoria")
        .prefetch_related("fotos")
        .filter(
            Q(
                status=SolicitacaoServico.Status.ABERTA,
                prestador_destino__isnull=True,
                categoria__prestadores__prestador=prestador,
            )
            | Q(status=SolicitacaoServico.Status.ABERTA, prestador_destino=prestador)
            | Q(orcamentos__prestador=prestador)
        )
        .distinct(),
        pk=solicitacao_id,
    )

    contexto = contexto_portal_prestador(
        request.usuario_logado,
        "solicitacoes"
    )

    contexto["solicitacao_detalhe"] = solicitacao

    contexto["meu_orcamento"] = Orcamento.objects.filter(
        solicitacao=solicitacao,
        prestador=prestador
    ).first()

    return render(
        request,
        "portal/prestador/dashboard.html",
        contexto
    )


@prestador_required
def enviar_orcamento_view(request, solicitacao_id):
    prestador = request.prestador_logado

    url_detalhe = reverse(
        "prestador_detalhe_solicitacao",
        args=[solicitacao_id]
    )

    if request.method != "POST":
        return redirect(url_detalhe)

    solicitacao = get_object_or_404(
        _solicitacoes_abertas_do_prestador(prestador).distinct(),
        pk=solicitacao_id
    )

    if Orcamento.objects.filter(
        solicitacao=solicitacao,
        prestador=prestador
    ).exists():
        messages.error(
            request,
            "Você já enviou um orçamento para esta solicitação."
        )
        return redirect(url_detalhe)

    form = OrcamentoForm(request.POST)

    if form.is_valid():
        orcamento = form.save(commit=False)
        orcamento.solicitacao = solicitacao
        orcamento.prestador = prestador
        orcamento.save()

        messages.success(request, "Orçamento enviado!")
        return redirect(url_detalhe)

    messages.error(
        request,
        "Não foi possível enviar o orçamento. Confira os campos."
    )

    contexto = contexto_portal_prestador(
        request.usuario_logado,
        "solicitacoes"
    )

    contexto["solicitacao_detalhe"] = solicitacao
    contexto["meu_orcamento"] = None
    contexto["orcamento_form"] = form

    return render(
        request,
        "portal/prestador/dashboard.html",
        contexto
    )


@prestador_required
def concluir_servico_view(request, servico_id):
    url_servicos = f"{reverse('portal_prestador')}?aba=servicos"

    servico = get_object_or_404(
        Servico,
        pk=servico_id,
        orcamento__prestador=request.prestador_logado,
    )

    if request.method != "POST":
        return redirect(url_servicos)

    if servico.status != Servico.Status.EM_ANDAMENTO:
        messages.error(request, "Este serviço não está em andamento.")
        return redirect(url_servicos)

    servico.status = Servico.Status.AGUARDANDO
    servico.save(update_fields=["status"])

    messages.success(
        request,
        "Serviço marcado como finalizado! Agora o síndico precisa confirmar a conclusão."
    )

    return redirect(url_servicos)

@sindico_required
def responder_conclusao_view(request, servico_id):
    url_servicos = f"{reverse('portal_sindico')}?aba=servicos"

    servico = get_object_or_404(
        Servico.objects.select_related("orcamento__solicitacao"),
        pk=servico_id,
        orcamento__solicitacao__condominio__sindico=request.sindico_logado,
    )

    if request.method != "POST":
        return redirect(url_servicos)

    if servico.status != Servico.Status.AGUARDANDO:
        messages.error(request, "Este serviço não está aguardando confirmação.")
        return redirect(url_servicos)

    acao = request.POST.get("acao")

    if acao == "confirmar":
        with transaction.atomic():
            servico.status = Servico.Status.CONCLUIDO
            servico.data_conclusao = timezone.now()
            servico.save(update_fields=["status", "data_conclusao"])

            solicitacao = servico.orcamento.solicitacao
            solicitacao.status = SolicitacaoServico.Status.CONCLUIDA
            solicitacao.save(update_fields=["status"])

        messages.success(request, "Serviço concluído! Agora você pode avaliar o prestador.")

    elif acao == "contestar":
        servico.status = Servico.Status.EM_ANDAMENTO
        servico.save(update_fields=["status"])

        messages.success(
            request,
            "O serviço voltou para Em andamento. Combine os ajustes com o prestador pelo chat."
        )

    return redirect(url_servicos)

@sindico_required
def favoritos_view(request):
    usuario = request.usuario_logado

    favoritos = (
        Favorito.objects.filter(sindico=request.sindico_logado)
        .select_related("prestador__usuario")
        .prefetch_related("prestador__categorias__categoria")
    )

    portal = usuario.portal
    contexto = import_string(portal["contexto"])(usuario, "favoritos")
    contexto.update({
        "mostrar_favoritos": True,
        "favoritos_lista": [f.prestador for f in favoritos],
    })
    return render(request, portal["template"], contexto)
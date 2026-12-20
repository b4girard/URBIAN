from django.db.models import F, Max, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.module_loading import import_string

from agenda.models import PropostaAgendamento
from agenda.utils import papel_no_servico
from servicos.models import Servico
from usuarios.decorators import login_required_usuario

from .models import Conversa

ORIGENS_CHAT = ("servicos", "conversas", "agenda")


def _origem_do_chat(request, servico_id, portal):
    chave = f"chat_origem_{servico_id}"
    origem = request.GET.get("de")

    if origem in ORIGENS_CHAT:
        request.session[chave] = origem
    else:
        origem = request.session.get(chave)

    if origem == "conversas":
        return reverse("chat_lista"), "Conversas", "conversas"
    if origem == "agenda":
        return reverse("agenda_calendario"), "Agenda", "agenda"
    return f"{reverse(portal['url'])}?aba=servicos", "Serviços", "servicos"


@login_required_usuario
def conversa_view(request, servico_id):
    usuario = request.usuario_logado

    servico = get_object_or_404(
        Servico.objects.select_related(
            "orcamento__prestador__usuario",
            "orcamento__solicitacao__condominio__sindico__usuario",
        ),
        pk=servico_id,
    )

    # Só o síndico do condomínio e o prestador contratado entram na conversa
    papel = papel_no_servico(usuario, servico)
    if papel is None:
        raise Http404

    orcamento = servico.orcamento
    outro = orcamento.prestador.usuario if papel == "sindico" else orcamento.solicitacao.condominio.sindico.usuario

    # A conversa é criada na primeira vez que alguém abre o chat do serviço
    conversa, _ = Conversa.objects.get_or_create(servico=servico)
    conversa.servico = servico

    conversa.mensagens.exclude(autor=usuario).filter(lida=False).update(lida=True)

    mensagens = (conversa.mensagens
                 .select_related("autor", "proposta")
                 .prefetch_related("proposta__horarios"))

    portal = usuario.portal
    url_voltar, rotulo_voltar, destaque_nav = _origem_do_chat(request, servico_id, portal)
    contexto = import_string(portal["contexto"])(usuario, "chat")
    contexto.update({
        "conversa": conversa,
        "servico_chat": servico,
        "outro": outro,
        "mensagens_chat": mensagens,
        "papel": papel,
        "tem_pendente": servico.propostas.filter(status=PropostaAgendamento.Status.PENDENTE).exists(),
        "assuntos": PropostaAgendamento.Assunto.choices,
        "url_voltar": url_voltar,
        "rotulo_voltar": rotulo_voltar,
        "destaque_nav": destaque_nav,
    })

    return render(request, portal["template"], contexto)

@login_required_usuario
def lista_view(request):
    usuario = request.usuario_logado

    conversas = (
        Conversa.objects.filter(
            Q(servico__orcamento__prestador__usuario=usuario)
            | Q(servico__orcamento__solicitacao__condominio__sindico__usuario=usuario)
        )
        .select_related(
            "servico__orcamento__solicitacao__condominio__sindico__usuario",
            "servico__orcamento__prestador__usuario",
        )
        .annotate(ultima_data=Max("mensagens__data_envio"))
        .order_by(F("ultima_data").desc(nulls_last=True))
    )

    itens = []
    for c in conversas:
        servico = c.servico
        orcamento = servico.orcamento
        if papel_no_servico(usuario, servico) == "prestador":
            outro = orcamento.solicitacao.condominio.sindico.usuario
        else:
            outro = orcamento.prestador.usuario

        itens.append({
            "servico_id": servico.id_servico,
            "titulo": orcamento.solicitacao.titulo,
            "condominio": orcamento.solicitacao.condominio.nome,
            "outro": outro,
            "aberta": c.aberta,
            "ultima": c.mensagens.select_related("autor").order_by("-data_envio", "-pk").first(),
            "nao_lidas": c.mensagens.filter(lida=False).exclude(autor=usuario).count(),
        })

    portal = usuario.portal
    contexto = import_string(portal["contexto"])(usuario, "conversas")
    contexto.update({
        "mostrar_conversas": True,
        "conversas_abertas": [i for i in itens if i["aberta"]],
        "conversas_encerradas": [i for i in itens if not i["aberta"]],
    })
    return render(request, portal["template"], contexto)

@login_required_usuario
def perfil_sindico_view(request, servico_id):
    """O prestador vê o síndico e o condomínio do serviço em que está envolvido."""
    usuario = request.usuario_logado

    servico = get_object_or_404(
        Servico.objects.select_related(
            "orcamento__prestador__usuario",
            "orcamento__solicitacao__condominio__sindico__usuario",
        ),
        pk=servico_id,
    )

    if papel_no_servico(usuario, servico) != "prestador":
        raise Http404

    condominio = servico.orcamento.solicitacao.condominio

    portal = usuario.portal
    contexto = import_string(portal["contexto"])(usuario, "perfil_sindico")
    contexto["destaque_nav"] = _origem_do_chat(request, servico_id, portal)[2]
    contexto.update({
        "servico_perfil": servico,
        "sindico_perfil": condominio.sindico.usuario,
        "condominio_perfil": condominio,
    })
    return render(request, portal["template"], contexto)
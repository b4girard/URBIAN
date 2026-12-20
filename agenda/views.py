import calendar
from datetime import datetime, time, timedelta

from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.module_loading import import_string

from chat.models import Conversa, Mensagem
from servicos.models import Servico
from usuarios.decorators import login_required_usuario

from .models import HorarioProposto, PropostaAgendamento
from .utils import avisar_chat, conflito_de_horario, papel_no_servico

Status = PropostaAgendamento.Status


def _carregar_servico(servico_id):
    return get_object_or_404(
        Servico.objects.select_related(
            "orcamento__prestador__usuario",
            "orcamento__solicitacao__condominio__sindico__usuario",
        ),
        pk=servico_id,
    )


def _servico_e_papel(request, servico_id):
    servico = _carregar_servico(servico_id)
    papel = papel_no_servico(request.usuario_logado, servico)
    if papel is None:
        raise Http404
    return servico, papel


def _proposta_e_papel(request, proposta_id):
    proposta = get_object_or_404(PropostaAgendamento, pk=proposta_id)
    servico = _carregar_servico(proposta.servico_id)
    papel = papel_no_servico(request.usuario_logado, servico)
    if papel is None:
        raise Http404
    return proposta, servico, papel


def _conversa(servico):
    conversa, _ = Conversa.objects.get_or_create(servico=servico)
    conversa.servico = servico
    return conversa


def _hora(data_hora):
    return timezone.localtime(data_hora).strftime("%d/%m às %H:%M")


@login_required_usuario
def propor_view(request, servico_id):
    servico, papel = _servico_e_papel(request, servico_id)
    if papel != "prestador":
        raise Http404

    destino = redirect("chat_conversa", servico_id=servico.id_servico)
    if request.method != "POST":
        return destino

    conversa = _conversa(servico)
    if not conversa.aberta:
        messages.error(request, "A conversa deste serviço está encerrada.")
        return destino

    if servico.propostas.filter(status=Status.PENDENTE).exists():
        messages.error(request, "Já existe uma proposta aguardando resposta. Retire-a para propor outra.")
        return destino

    assunto = request.POST.get("assunto")
    if assunto not in PropostaAgendamento.Assunto.values:
        assunto = PropostaAgendamento.Assunto.EXECUCAO

    prestador = servico.orcamento.prestador
    agora = timezone.now()
    horarios = []

    for valor in request.POST.getlist("horario")[:3]:
        valor = valor.strip()
        if not valor:
            continue
        try:
            data_hora = timezone.make_aware(datetime.strptime(valor, "%Y-%m-%dT%H:%M"))
        except ValueError:
            messages.error(request, "Data ou hora inválida.")
            return destino

        if data_hora <= agora:
            messages.error(request, "Escolha horários no futuro.")
            return destino
        if data_hora in horarios:
            continue
        if conflito_de_horario(prestador, data_hora):
            messages.error(request, f"Você já tem um serviço marcado perto de {_hora(data_hora)}.")
            return destino
        horarios.append(data_hora)

    if not horarios:
        messages.error(request, "Informe pelo menos um horário.")
        return destino

    with transaction.atomic():
        proposta = PropostaAgendamento.objects.create(servico=servico, assunto=assunto)
        HorarioProposto.objects.bulk_create(
            [HorarioProposto(proposta=proposta, data_hora=h) for h in sorted(horarios)]
        )
        Mensagem.objects.create(
            conversa=conversa, autor=request.usuario_logado,
            texto="Propôs horários para o serviço.", proposta=proposta,
        )

    avisar_chat(conversa.id_conversa, proposta.id_proposta)
    messages.success(request, "Proposta enviada! Agora o síndico escolhe o horário.")
    return destino


@login_required_usuario
def escolher_view(request, proposta_id):
    proposta, servico, papel = _proposta_e_papel(request, proposta_id)
    if papel != "sindico":
        raise Http404

    destino = redirect("chat_conversa", servico_id=servico.id_servico)
    if request.method != "POST":
        return destino

    conversa = _conversa(servico)
    if proposta.status != Status.PENDENTE or not conversa.aberta:
        messages.error(request, "Esta proposta não está mais aguardando escolha.")
        return destino

    horario_id = request.POST.get("horario_id", "")
    horario = proposta.horarios.filter(pk=horario_id).first() if horario_id.isdigit() else None
    if horario is None:
        messages.error(request, "Horário inválido.")
        return destino

    if horario.data_hora <= timezone.now():
        messages.error(request, "Este horário já passou. Peça ao prestador novas opções.")
        return destino

    if conflito_de_horario(servico.orcamento.prestador, horario.data_hora, ignorar_proposta=proposta):
        messages.error(request, "O prestador já tem outro serviço marcado nesse horário. Peça novas opções.")
        return destino

    with transaction.atomic():
        horario.escolhido = True
        horario.save(update_fields=["escolhido"])
        proposta.status = Status.CONFIRMADA
        proposta.save(update_fields=["status"])

    avisar_chat(conversa.id_conversa, proposta.id_proposta)
    messages.success(request, f"Agendado para {_hora(horario.data_hora)}.")
    return destino


@login_required_usuario
def recusar_view(request, proposta_id):
    proposta, servico, papel = _proposta_e_papel(request, proposta_id)
    if papel != "sindico":
        raise Http404

    destino = redirect("chat_conversa", servico_id=servico.id_servico)
    if request.method != "POST":
        return destino

    conversa = _conversa(servico)
    if proposta.status != Status.PENDENTE or not conversa.aberta:
        messages.error(request, "Esta proposta não está mais aguardando escolha.")
        return destino

    proposta.status = Status.RECUSADA
    proposta.save(update_fields=["status"])

    avisar_chat(conversa.id_conversa, proposta.id_proposta)
    messages.success(request, "Você avisou que nenhum horário serve. Combinem pelo chat.")
    return destino


@login_required_usuario
def cancelar_view(request, proposta_id):
    proposta, servico, papel = _proposta_e_papel(request, proposta_id)

    destino = redirect("chat_conversa", servico_id=servico.id_servico)
    if request.method != "POST":
        return destino

    conversa = _conversa(servico)
    if not conversa.aberta or proposta.status not in (Status.PENDENTE, Status.CONFIRMADA):
        messages.error(request, "Não é possível cancelar este agendamento.")
        return destino

    # Proposta pendente: só o prestador retira (o síndico usa Nenhum horário serve)
    if proposta.status == Status.PENDENTE and papel != "prestador":
        raise Http404

    proposta.status = Status.CANCELADA
    proposta.save(update_fields=["status"])

    avisar_chat(conversa.id_conversa, proposta.id_proposta)
    messages.success(request, "Agendamento cancelado. O prestador pode propor novos horários.")
    return destino


@login_required_usuario
def cartao_view(request, proposta_id):
    """Devolve só o HTML do cartão, para atualizar a conversa ao vivo."""
    proposta, servico, papel = _proposta_e_papel(request, proposta_id)
    return render(request, "agenda/cartao.html", {
        "p": proposta,
        "papel": papel,
        "conversa": _conversa(servico),
    })

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]


def _ler_mes(valor):
    """Lê 'AAAA-MM' da URL; se vier algo estranho, usa o mês atual."""
    hoje = timezone.localdate()
    try:
        ano, mes = (int(p) for p in valor.split("-"))
        if not (2000 <= ano <= 2100 and 1 <= mes <= 12):
            raise ValueError
    except (ValueError, AttributeError):
        return hoje.year, hoje.month
    return ano, mes


def _evento(horario, usuario):
    servico = horario.proposta.servico
    orcamento = servico.orcamento
    if papel_no_servico(usuario, servico) == "prestador":
        outro = orcamento.solicitacao.condominio.sindico.usuario.nome
    else:
        outro = orcamento.prestador.usuario.nome
    local = timezone.localtime(horario.data_hora)
    return {
        "servico_id": horario.proposta.servico_id,
        "data": local,
        "hora": local.strftime("%H:%M"),
        "titulo": orcamento.solicitacao.titulo,
        "condominio": orcamento.solicitacao.condominio.nome,
        "outro": outro,
        "assunto": horario.proposta.get_assunto_display(),
    }

@login_required_usuario
def calendario_view(request):
    usuario = request.usuario_logado

    ano, mes = _ler_mes(request.GET.get("mes"))
    semanas_datas = calendar.Calendar(firstweekday=6).monthdatescalendar(ano, mes)  # domingo primeiro
    inicio = timezone.make_aware(datetime.combine(semanas_datas[0][0], time.min))
    fim = timezone.make_aware(datetime.combine(semanas_datas[-1][-1] + timedelta(days=1), time.min))

    base = HorarioProposto.objects.filter(
        escolhido=True, proposta__status=Status.CONFIRMADA,
    ).select_related(
        "proposta__servico__orcamento__solicitacao__condominio__sindico__usuario",
        "proposta__servico__orcamento__prestador__usuario",
    )
    base = base.filter(
        Q(proposta__servico__orcamento__prestador__usuario=usuario)
        | Q(proposta__servico__orcamento__solicitacao__condominio__sindico__usuario=usuario)
    )

    por_dia = {}
    for h in base.filter(data_hora__gte=inicio, data_hora__lt=fim):
        evento = _evento(h, usuario)
        por_dia.setdefault(evento["data"].date(), []).append(evento)

    hoje = timezone.localdate()
    semanas = [
        [{"data": d, "no_mes": d.month == mes, "hoje": d == hoje, "eventos": por_dia.get(d, [])}
         for d in semana]
        for semana in semanas_datas
    ]

    anterior = (ano, mes - 1) if mes > 1 else (ano - 1, 12)
    proximo = (ano, mes + 1) if mes < 12 else (ano + 1, 1)

    proximos = [_evento(h, usuario) for h in base.filter(data_hora__gte=timezone.now())[:5]]

    portal = usuario.portal
    contexto = import_string(portal["contexto"])(usuario, "agenda")
    contexto.update({
        "agenda_semanas": semanas,
        "agenda_titulo": f"{MESES[mes - 1].capitalize()} de {ano}",
        "agenda_anterior": f"{anterior[0]}-{anterior[1]:02d}",
        "agenda_proximo": f"{proximo[0]}-{proximo[1]:02d}",
        "agenda_proximos": proximos,
    })
    return render(request, portal["template"], contexto)
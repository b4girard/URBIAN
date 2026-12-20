from datetime import timedelta

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from .models import HorarioProposto, PropostaAgendamento

JANELA_CONFLITO = timedelta(hours=1)


def papel_no_servico(usuario, servico):
    """Devolve 'sindico', 'prestador' ou None (quem não participa do serviço)."""
    orcamento = servico.orcamento
    if usuario.id_usuario == orcamento.solicitacao.condominio.sindico.usuario_id:
        return "sindico"
    if usuario.id_usuario == orcamento.prestador.usuario_id:
        return "prestador"
    return None


def conflito_de_horario(prestador, data_hora, ignorar_proposta=None):
    """True se o prestador já tem outro agendamento confirmado até 1 hora perto desse horário."""
    conflitos = HorarioProposto.objects.filter(
        escolhido=True,
        proposta__status=PropostaAgendamento.Status.CONFIRMADA,
        proposta__servico__orcamento__prestador=prestador,
        data_hora__gt=data_hora - JANELA_CONFLITO,
        data_hora__lt=data_hora + JANELA_CONFLITO,
    )
    if ignorar_proposta is not None:
        conflitos = conflitos.exclude(proposta=ignorar_proposta)
    return conflitos.exists()


def avisar_chat(conversa_id, proposta_id):
    """Avisa quem está com a conversa aberta para atualizar o cartão na hora."""
    async_to_sync(get_channel_layer().group_send)(
        f"chat_{conversa_id}",
        {"type": "chat.agenda", "proposta_id": proposta_id},
    )
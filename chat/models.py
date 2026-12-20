from django.db import models

from servicos.models import Servico
from usuarios.models import Usuario

TAMANHO_MAX_MENSAGEM = 1000


class Conversa(models.Model):
    """Uma conversa por serviço: nasce quando o orçamento é aceito."""
    id_conversa = models.AutoField(db_column="ID_conversa", primary_key=True)
    servico = models.OneToOneField(Servico, on_delete=models.CASCADE, db_column="ID_servico",
                                   related_name="conversa")
    data_criacao = models.DateTimeField(db_column="data_criacao", auto_now_add=True)

    class Meta:
        db_table = "CONVERSA"
        managed = True

    @property
    def aberta(self):
        return self.servico.status in (
            Servico.Status.EM_ANDAMENTO,
            Servico.Status.AGUARDANDO,
        )

    def participantes_ids(self):
        orcamento = self.servico.orcamento
        return {
            orcamento.solicitacao.condominio.sindico.usuario_id,
            orcamento.prestador.usuario_id,
        }

    def __str__(self):
        return f"Conversa do serviço {self.servico_id}"


class Mensagem(models.Model):
    id_mensagem = models.AutoField(db_column="ID_mensagem", primary_key=True)
    conversa = models.ForeignKey(Conversa, on_delete=models.CASCADE, db_column="ID_conversa",
                                 related_name="mensagens")
    autor = models.ForeignKey(Usuario, on_delete=models.CASCADE, db_column="ID_autor",
                              related_name="mensagens_enviadas")
    texto = models.TextField(db_column="texto", max_length=TAMANHO_MAX_MENSAGEM)
    data_envio = models.DateTimeField(db_column="data_envio", auto_now_add=True)
    lida = models.BooleanField(db_column="lida", default=False)
    proposta = models.ForeignKey("agenda.PropostaAgendamento", on_delete=models.CASCADE,
                                 null=True, blank=True, db_column="ID_proposta",
                                 related_name="mensagens")

    class Meta:
        db_table = "MENSAGEM"
        managed = True
        ordering = ["data_envio", "id_mensagem"]

    def __str__(self):
        return f"Mensagem {self.id_mensagem} de {self.autor}"
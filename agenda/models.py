from django.db import models

from servicos.models import Servico


class PropostaAgendamento(models.Model):

    class Assunto(models.TextChoices):
        VISITA = "visita", "Visita técnica"
        EXECUCAO = "execucao", "Execução do serviço"
        UNICA = "unica", "Visita e execução (única)"

    class Status(models.TextChoices):
        PENDENTE = "pendente", "Aguardando escolha"
        CONFIRMADA = "confirmada", "Confirmada"
        RECUSADA = "recusada", "Nenhum horário serve"
        CANCELADA = "cancelada", "Cancelada"

    id_proposta = models.AutoField(db_column="ID_proposta", primary_key=True)
    servico = models.ForeignKey(Servico, on_delete=models.CASCADE, db_column="ID_servico",
                                related_name="propostas")
    assunto = models.CharField(db_column="assunto", max_length=20, choices=Assunto.choices,
                               default=Assunto.EXECUCAO)
    status = models.CharField(db_column="status", max_length=20, choices=Status.choices,
                              default=Status.PENDENTE)
    data_criacao = models.DateTimeField(db_column="data_criacao", auto_now_add=True)

    class Meta:
        db_table = "PROPOSTA_AGENDAMENTO"
        managed = True
        ordering = ["data_criacao", "id_proposta"]

    def __str__(self):
        return f"Proposta {self.id_proposta} do serviço {self.servico_id}"


class HorarioProposto(models.Model):
    id_horario = models.AutoField(db_column="ID_horario", primary_key=True)
    proposta = models.ForeignKey(PropostaAgendamento, on_delete=models.CASCADE, db_column="ID_proposta",
                                 related_name="horarios")
    data_hora = models.DateTimeField(db_column="data_hora")
    escolhido = models.BooleanField(db_column="escolhido", default=False)

    class Meta:
        db_table = "HORARIO_PROPOSTO"
        managed = True
        ordering = ["data_hora"]

    def __str__(self):
        return f"{self.data_hora:%d/%m/%Y %H:%M}"

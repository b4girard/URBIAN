import os
import uuid

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from condominios.models import Condominio
from usuarios.models import Prestador, Sindico


class Categoria(models.Model):
    id_categoria = models.AutoField(db_column="ID_categoria", primary_key=True)
    nome = models.CharField(db_column="nome", max_length=100, unique=True)
    ativa = models.BooleanField(db_column="ativa", default=True)

    class Meta:
        db_table = "CATEGORIA"
        managed = True
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class CategoriaPrestador(models.Model):
    """Em quais categorias cada prestador atua."""
    id_categoria_prestador = models.AutoField(db_column="ID_categoria_prestador", primary_key=True)
    prestador = models.ForeignKey(Prestador, on_delete=models.CASCADE, db_column="ID_prestador",
                                  related_name="categorias")
    categoria = models.ForeignKey(Categoria, on_delete=models.CASCADE, db_column="ID_categoria",
                                  related_name="prestadores")

    class Meta:
        db_table = "CATEGORIA_PRESTADOR"
        managed = True
        unique_together = ("prestador", "categoria")

    def __str__(self):
        return f"{self.prestador} - {self.categoria}"


class SolicitacaoServico(models.Model):
    class Status(models.TextChoices):
        ABERTA = "aberta", "Aberta"
        EM_ANDAMENTO = "em_andamento", "Em andamento"
        CONCLUIDA = "concluida", "Concluída"
        CANCELADA = "cancelada", "Cancelada"

    id_solicitacao = models.AutoField(db_column="ID_solicitacao", primary_key=True)
    condominio = models.ForeignKey(Condominio, on_delete=models.CASCADE, db_column="ID_condominio",
                                   related_name="solicitacoes")
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, db_column="ID_categoria",
                                  related_name="solicitacoes")
    titulo = models.CharField(db_column="titulo", max_length=150)
    descricao = models.TextField(db_column="descricao")
    prazo_desejado = models.DateField(db_column="prazo_desejado", blank=True, null=True)
    status = models.CharField(db_column="status", max_length=20, choices=Status.choices, default=Status.ABERTA)
    data_criacao = models.DateTimeField(db_column="data_criacao", auto_now_add=True)
    prestador_destino = models.ForeignKey(
        Prestador, on_delete=models.SET_NULL, null=True, blank=True,
        db_column="ID_prestador_destino", related_name="solicitacoes_diretas",
    )

    class Meta:
        db_table = "SOLICITACAO_SERVICO"
        managed = True
        ordering = ["-data_criacao"]

    def __str__(self):
        return f"{self.titulo} ({self.condominio.nome})"



def caminho_foto_solicitacao(instance, filename):
    extensao = os.path.splitext(filename)[1].lower()
    return f"fotos/solicitacoes/{uuid.uuid4().hex}{extensao}"


class FotoSolicitacao(models.Model):
    """Fotos que o síndico anexa para mostrar o problema ao prestador."""
    id_foto = models.AutoField(db_column="ID_foto", primary_key=True)
    solicitacao = models.ForeignKey(SolicitacaoServico, on_delete=models.CASCADE, db_column="ID_solicitacao",
                                    related_name="fotos")
    imagem = models.ImageField(db_column="imagem", upload_to=caminho_foto_solicitacao, max_length=255)
    data_envio = models.DateTimeField(db_column="data_envio", auto_now_add=True)

    class Meta:
        db_table = "FOTO_SOLICITACAO"
        managed = True
        ordering = ["id_foto"]

    def __str__(self):
        return f"Foto {self.id_foto} - {self.solicitacao.titulo}"


class Orcamento(models.Model):
    class Status(models.TextChoices):
        ENVIADO = "enviado", "Enviado"
        ACEITO = "aceito", "Aceito"
        RECUSADO = "recusado", "Recusado"

    id_orcamento = models.AutoField(db_column="ID_orcamento", primary_key=True)
    solicitacao = models.ForeignKey(SolicitacaoServico, on_delete=models.CASCADE, db_column="ID_solicitacao",
                                    related_name="orcamentos")
    prestador = models.ForeignKey(Prestador, on_delete=models.CASCADE, db_column="ID_prestador",
                                  related_name="orcamentos")
    valor = models.DecimalField(db_column="valor", max_digits=10, decimal_places=2)
    prazo_dias = models.PositiveIntegerField(db_column="prazo_dias")
    descricao = models.TextField(db_column="descricao", blank=True)
    status = models.CharField(db_column="status", max_length=20, choices=Status.choices, default=Status.ENVIADO)
    data_envio = models.DateTimeField(db_column="data_envio", auto_now_add=True)

    class Meta:
        db_table = "ORCAMENTO"
        managed = True
        ordering = ["-data_envio"]
        unique_together = ("solicitacao", "prestador")  # um orçamento por prestador em cada solicitação

    def __str__(self):
        return f"Orçamento de {self.prestador} para {self.solicitacao.titulo}"


class Servico(models.Model):
    """Nasce quando o síndico aceita um orçamento."""
    class Status(models.TextChoices):
        EM_ANDAMENTO = "em_andamento", "Em andamento"
        AGUARDANDO = "aguardando", "Aguardando confirmação"
        CONCLUIDO = "concluido", "Concluído"

    id_servico = models.AutoField(db_column="ID_servico", primary_key=True)
    orcamento = models.OneToOneField(Orcamento, on_delete=models.CASCADE, db_column="ID_orcamento",
                                     related_name="servico")
    status = models.CharField(db_column="status", max_length=20, choices=Status.choices,
                              default=Status.EM_ANDAMENTO)
    data_inicio = models.DateTimeField(db_column="data_inicio", auto_now_add=True)
    data_conclusao = models.DateTimeField(db_column="data_conclusao", blank=True, null=True)

    class Meta:
        db_table = "SERVICO"
        managed = True

    def __str__(self):
        return f"Serviço {self.id_servico} - {self.orcamento.solicitacao.titulo}"


class CriterioAvaliacao(models.Model):
    """Cada campo do formulário de avaliação. O admin cria, edita e ativa/desativa."""
    id_criterio = models.AutoField(db_column="ID_criterio", primary_key=True)
    nome = models.CharField(db_column="nome", max_length=60, unique=True)
    ordem = models.PositiveSmallIntegerField(db_column="ordem", default=0)
    ativo = models.BooleanField(db_column="ativo", default=True)

    class Meta:
        db_table = "CRITERIO_AVALIACAO"
        managed = True
        ordering = ["ordem", "nome"]

    def __str__(self):
        return self.nome


class ConfiguracaoAvaliacao(models.Model):
    """Configuração única do formulário (sempre existe só o registro de id 1)."""
    pedir_comentario = models.BooleanField(db_column="pedir_comentario", default=True)
    permitir_fotos = models.BooleanField(db_column="permitir_fotos", default=True)

    class Meta:
        db_table = "CONFIGURACAO_AVALIACAO"
        managed = True

    @classmethod
    def obter(cls):
        return cls.objects.get_or_create(pk=1)[0]


def garantir_criterios_padrao():
    """Se o admin ainda não criou nenhum critério, cria Qualidade e Pontualidade."""
    if not CriterioAvaliacao.objects.exists():
        CriterioAvaliacao.objects.create(nome="Qualidade", ordem=1)
        CriterioAvaliacao.objects.create(nome="Pontualidade", ordem=2)


class Avaliacao(models.Model):
    id_avaliacao = models.AutoField(db_column="ID_avaliacao", primary_key=True)
    servico = models.OneToOneField(Servico, on_delete=models.CASCADE, db_column="ID_servico",
                                   related_name="avaliacao")
    comentario = models.TextField(db_column="comentario", blank=True)
    data_avaliacao = models.DateTimeField(db_column="data_avaliacao", auto_now_add=True)

    class Meta:
        db_table = "AVALIACAO"
        managed = True

    @property
    def media(self):
        notas = [n.nota for n in self.notas.all()]
        return round(sum(notas) / len(notas), 1) if notas else None

    def __str__(self):
        return f"Avaliação do serviço {self.servico_id}"


class NotaAvaliacao(models.Model):
    """A nota de um critério dentro de uma avaliação. O histórico fica mesmo se o critério for desativado."""
    id_nota = models.AutoField(db_column="ID_nota", primary_key=True)
    avaliacao = models.ForeignKey(Avaliacao, on_delete=models.CASCADE, db_column="ID_avaliacao",
                                  related_name="notas")
    criterio = models.ForeignKey(CriterioAvaliacao, on_delete=models.PROTECT, db_column="ID_criterio",
                                 related_name="notas")
    nota = models.PositiveSmallIntegerField(db_column="nota",
                                            validators=[MinValueValidator(1), MaxValueValidator(5)])

    class Meta:
        db_table = "NOTA_AVALIACAO"
        managed = True
        unique_together = ("avaliacao", "criterio")

    def __str__(self):
        return f"{self.criterio.nome}: {self.nota}"

def caminho_foto_avaliacao(instance, filename):
    extensao = os.path.splitext(filename)[1].lower()
    return f"fotos/avaliacoes/{uuid.uuid4().hex}{extensao}"


class FotoAvaliacao(models.Model):
    """Fotos que o síndico anexa ao avaliar um serviço."""
    id_foto = models.AutoField(db_column="ID_foto", primary_key=True)
    avaliacao = models.ForeignKey(Avaliacao, on_delete=models.CASCADE, db_column="ID_avaliacao",
                                  related_name="fotos")
    imagem = models.ImageField(db_column="imagem", upload_to=caminho_foto_avaliacao, max_length=255)
    data_envio = models.DateTimeField(db_column="data_envio", auto_now_add=True)

    class Meta:
        db_table = "FOTO_AVALIACAO"
        managed = True
        ordering = ["id_foto"]

    def __str__(self):
        return f"Foto {self.id_foto} da avaliação {self.avaliacao_id}"

class Favorito(models.Model):
    """Prestadores que o síndico marcou como favoritos."""
    id_favorito = models.AutoField(db_column="ID_favorito", primary_key=True)
    sindico = models.ForeignKey(Sindico, on_delete=models.CASCADE, db_column="ID_sindico",
                                related_name="favoritos")
    prestador = models.ForeignKey(Prestador, on_delete=models.CASCADE, db_column="ID_prestador",
                                  related_name="favoritado_por")
    data_criacao = models.DateTimeField(db_column="data_criacao", auto_now_add=True)

    class Meta:
        db_table = "FAVORITO"
        managed = True
        unique_together = ("sindico", "prestador")

    def __str__(self):
        return f"{self.sindico} favoritou {self.prestador}"
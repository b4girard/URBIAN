import os
import uuid

from django.db import models
from django.db.models import Q
from django.utils import timezone

from usuarios.models import Sindico


def caminho_foto_principal(instance, filename):
    extensao = os.path.splitext(filename)[1].lower()
    return f"fotos/condominios/principal/{uuid.uuid4().hex}{extensao}"


def caminho_foto_carrossel(instance, filename):
    extensao = os.path.splitext(filename)[1].lower()
    return f"fotos/condominios/carrossel/{uuid.uuid4().hex}{extensao}"


class Condominio(models.Model):
    id_condominio = models.AutoField(db_column="ID_condominio", primary_key=True)
    sindico = models.ForeignKey(Sindico, on_delete=models.CASCADE, db_column="ID_sindico", related_name="condominios")
    cnpj = models.CharField(db_column="cnpj", max_length=18, unique=True)
    nome = models.CharField(db_column="nome", max_length=255)
    cep = models.CharField(db_column="cep", max_length=9)
    logradouro = models.CharField(db_column="logradouro", max_length=255)
    numero = models.CharField(db_column="numero", max_length=20)
    complemento = models.CharField(db_column="complemento", max_length=255, blank=True, null=True)
    bairro = models.CharField(db_column="bairro", max_length=100)
    cidade = models.CharField(db_column="cidade", max_length=100)
    estado = models.CharField(db_column="estado", max_length=2)
    foto_principal = models.ImageField(db_column="foto_principal", upload_to=caminho_foto_principal, max_length=255,
                                       blank=True, null=True)
    mandato_inicio = models.DateField("Início do mandato", null=True, blank=True)
    mandato_fim = models.DateField("Fim do mandato", null=True, blank=True)

    @property
    def mandato_vencido(self):
        return self.mandato_fim is not None and self.mandato_fim < timezone.localdate()

    @property
    def dias_para_vencer(self):
        if self.mandato_fim is None:
            return None
        return (self.mandato_fim - timezone.localdate()).days

    @property
    def mandato_vencendo(self):
        dias = self.dias_para_vencer
        return dias is not None and 0 <= dias <= 30


    class Meta:
        db_table = "CONDOMINIO"
        managed = True

    def __str__(self):
        return self.nome

class FotoCondominio(models.Model):
    """Fotos extras do condomínio, exibidas no carrossel abaixo da foto principal."""
    id_foto = models.AutoField(db_column="ID_foto", primary_key=True)
    condominio = models.ForeignKey(Condominio, on_delete=models.CASCADE, db_column="ID_condominio",
                                   related_name="fotos")
    imagem = models.ImageField(db_column="imagem", upload_to=caminho_foto_carrossel, max_length=255)
    data_envio = models.DateTimeField(db_column="data_envio", auto_now_add=True)

    class Meta:
        db_table = "FOTO_CONDOMINIO"
        managed = True
        ordering = ["id_foto"]

    def __str__(self):
        return f"Foto {self.id_foto} - {self.condominio.nome}"

def filtro_mandato_vigente(prefixo=""):
    return (Q(**{f"{prefixo}mandato_fim__isnull": True})
            | Q(**{f"{prefixo}mandato_fim__gte": timezone.localdate()}))
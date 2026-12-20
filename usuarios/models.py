import os
import re
import uuid

from django.db import models

from .portais import PORTAIS

# Create your models here.

def caminho_foto_usuario(instance, filename):
    extensao = os.path.splitext(filename)[1].lower()
    return f"fotos/usuarios/{uuid.uuid4().hex}{extensao}"


class Usuario(models.Model):
    id_usuario = models.AutoField(db_column="ID_usuario", primary_key=True)
    cpf = models.CharField(db_column="cpf", max_length=255, unique=True)
    nome = models.CharField(db_column="nome", max_length=255)
    e_mail = models.EmailField(db_column="e_mail", max_length=255, unique=True)
    senha = models.CharField(db_column="senha", max_length=255)
    telefone = models.CharField(db_column="telefone", max_length=255)
    foto = models.ImageField(db_column="foto", upload_to=caminho_foto_usuario, max_length=255, blank=True, null=True)
    ativo = models.BooleanField(db_column="ativo", default=True)
    data_cadastro = models.DateTimeField(db_column="data_cadastro", auto_now_add=True)
    excluido = models.BooleanField(db_column="excluido", default=False)
    data_exclusao = models.DateTimeField(db_column="data_exclusao", blank=True, null=True)
    excluido_por = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="+", db_column="ID_excluido_por",
    )

    @property
    def tipo(self):
        for tipo in PORTAIS:
            if hasattr(self, tipo):  # acessores reversos do OneToOne: administrador, sindico, prestador
                return tipo
        return None

    @property
    def portal(self):
        return PORTAIS.get(self.tipo)

    @property
    def tipo_rotulo(self):
        return self.portal["rotulo"] if self.portal else "—"

    @property
    def telefone_formatado(self):
        """Telefone no formato (21) 99999-9999, mesmo que tenha sido salvo já formatado."""
        digitos = re.sub(r'\D', '', self.telefone or '')
        if len(digitos) == 11:
            return f'({digitos[:2]}) {digitos[2:7]}-{digitos[7:]}'
        if len(digitos) == 10:
            return f'({digitos[:2]}) {digitos[2:6]}-{digitos[6:]}'
        return self.telefone or '—'

    class Meta:
        db_table = "USUARIO"
        managed = True

    def __str__(self):
        return self.nome


class Administrador(models.Model):
    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE, db_column="ID_usuario", primary_key=True)

    class Meta:
        db_table = "ADMINISTRADOR"
        managed = True

    def __str__(self):
        return self.usuario.nome


class Prestador(models.Model):
    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE, db_column="ID_usuario", primary_key=True)
    regiao_atuacao = models.CharField(db_column="regiao_atuacao", max_length=100, blank=True, null=True)

    class Meta:
        db_table = "PRESTADOR"
        managed = True

    def __str__(self):
        return self.usuario.nome


class Sindico(models.Model):
    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE, db_column="ID_usuario", primary_key=True)

    class Meta:
        db_table = "SINDICO"
        managed = True

    def __str__(self):
        return self.usuario.nome
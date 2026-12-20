import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.utils import timezone

from usuarios.models import Usuario

from .models import TAMANHO_MAX_MENSAGEM, Conversa, Mensagem


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.conversa_id = self.scope["url_route"]["kwargs"]["conversa_id"]
        self.grupo = f"chat_{self.conversa_id}"
        self.no_grupo = False
        self.usuario_id = await self._usuario_id_da_sessao()

        await self.accept()

        if not self.usuario_id or not await self._pode_participar():
            await self.close(code=4403)
            return

        await self.channel_layer.group_add(self.grupo, self.channel_name)
        self.no_grupo = True

    async def disconnect(self, code):
        if self.no_grupo:
            await self.channel_layer.group_discard(self.grupo, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        if not self.no_grupo or not text_data:
            return

        try:
            dados = json.loads(text_data)
        except ValueError:
            return

        texto = str(dados.get("texto", "")).strip()
        if not texto or len(texto) > TAMANHO_MAX_MENSAGEM:
            return

        mensagem = await self._salvar(texto)

        if mensagem is None:
            await self.send(text_data=json.dumps({
                "tipo": "erro",
                "texto": "Esta conversa foi encerrada.",
            }))
            return

        await self.channel_layer.group_send(
            self.grupo, {"type": "chat.mensagem", "mensagem": mensagem}
        )

    async def chat_mensagem(self, event):
        mensagem = event["mensagem"]
        minha = mensagem["autor_id"] == self.usuario_id

        if not minha:
            await self._marcar_lida(mensagem["id"])

        await self.send(text_data=json.dumps({"tipo": "mensagem", "minha": minha, **mensagem}))

    @database_sync_to_async
    def _pode_participar(self):
        usuario_ok = Usuario.objects.filter(
            id_usuario=self.usuario_id, ativo=True, excluido=False
        ).exists()
        if not usuario_ok:
            return False

        conversa = (Conversa.objects
                    .select_related("servico__orcamento__prestador",
                                    "servico__orcamento__solicitacao__condominio__sindico")
                    .filter(pk=self.conversa_id)
                    .first())
        return conversa is not None and self.usuario_id in conversa.participantes_ids()

    @database_sync_to_async
    def _salvar(self, texto):
        conversa = Conversa.objects.select_related("servico").get(pk=self.conversa_id)

        if not conversa.aberta:
            return None

        mensagem = Mensagem.objects.create(
            conversa=conversa, autor_id=self.usuario_id, texto=texto
        )
        return {
            "id": mensagem.id_mensagem,
            "autor_id": self.usuario_id,
            "autor_nome": mensagem.autor.nome,
            "texto": mensagem.texto,
            "hora": timezone.localtime(mensagem.data_envio).strftime("%d/%m %H:%M"),
        }

    @database_sync_to_async
    def _marcar_lida(self, mensagem_id):
        Mensagem.objects.filter(pk=mensagem_id).update(lida=True)

    @database_sync_to_async
    def _usuario_id_da_sessao(self):
        # A sessão é carregada do banco, então precisa rodar em contexto síncrono
        return self.scope["session"].get("usuario_id")

    async def chat_agenda(self, event):
        await self.send(text_data=json.dumps({
            "tipo": "agenda",
            "proposta_id": event["proposta_id"],
        }))
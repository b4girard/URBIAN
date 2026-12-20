from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from chat.models import Conversa, Mensagem
from condominios.models import Condominio
from servicos.models import Categoria, Orcamento, Servico, SolicitacaoServico
from usuarios.models import Prestador


class Command(BaseCommand):
    help = "Cria um serviço EM ANDAMENTO, com conversa e duas mensagens, para testar o chat."

    def add_arguments(self, parser):
        parser.add_argument(
            "--sindico-email",
            help="E-mail do síndico dono do condomínio. Sem isso, usa o primeiro condomínio cadastrado.",
        )
        parser.add_argument(
            "--prestador-email",
            default="marcos@urbian.test",
            help="E-mail do prestador contratado (padrão: marcos@urbian.test).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        condominios = Condominio.objects.select_related("sindico__usuario")
        if options.get("sindico_email"):
            condominios = condominios.filter(sindico__usuario__e_mail=options["sindico_email"])

        condominio = condominios.order_by("nome").first()
        if condominio is None:
            raise CommandError("Nenhum condomínio encontrado. Rode antes: python manage.py popular_dados")

        prestador = (Prestador.objects.select_related("usuario")
                     .filter(usuario__e_mail=options["prestador_email"]).first())
        if prestador is None:
            raise CommandError(f"Não existe prestador com o e-mail {options['prestador_email']}.")

        categoria = (Categoria.objects.filter(prestadores__prestador=prestador).first()
                     or Categoria.objects.first())
        if categoria is None:
            raise CommandError("Nenhuma categoria cadastrada. Rode antes: python manage.py popular_dados")

        # Cada execução cria um serviço novo, numerado
        numero = SolicitacaoServico.objects.filter(titulo__startswith="Teste do chat").count() + 1

        solicitacao = SolicitacaoServico.objects.create(
            condominio=condominio,
            categoria=categoria,
            titulo=f"Teste do chat #{numero}",
            descricao="Serviço criado só para testar a conversa entre síndico e prestador.",
            status=SolicitacaoServico.Status.EM_ANDAMENTO,
        )
        orcamento = Orcamento.objects.create(
            solicitacao=solicitacao,
            prestador=prestador,
            valor=Decimal("300.00"),
            prazo_dias=2,
            descricao="Orçamento de teste.",
            status=Orcamento.Status.ACEITO,
        )
        servico = Servico.objects.create(orcamento=orcamento, status=Servico.Status.EM_ANDAMENTO)

        conversa = Conversa.objects.create(servico=servico)
        Mensagem.objects.create(
            conversa=conversa, autor=condominio.sindico.usuario,
            texto="Olá! Podemos combinar o horário da visita?",
        )
        Mensagem.objects.create(
            conversa=conversa, autor=prestador.usuario,
            texto="Olá! Posso passar amanhã de manhã. Pode ser?",
        )

        self.stdout.write(self.style.SUCCESS(f"Serviço em andamento criado: {solicitacao.titulo}"))
        self.stdout.write(f"  Condomínio: {condominio.nome}")
        self.stdout.write(f"  Síndico:    {condominio.sindico.usuario.e_mail}")
        self.stdout.write(f"  Prestador:  {prestador.usuario.e_mail}")
        self.stdout.write("Entre com os dois em navegadores diferentes e abra Serviços > Conversar.")
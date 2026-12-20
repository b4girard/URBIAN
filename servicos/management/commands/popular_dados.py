import os
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from condominios.models import Condominio
from servicos.models import (Avaliacao, Categoria, CategoriaPrestador, CriterioAvaliacao, NotaAvaliacao,
                             Orcamento, Servico, SolicitacaoServico, garantir_criterios_padrao)
from usuarios.models import Administrador, Prestador, Sindico, Usuario

SENHA_PADRAO = os.getenv("URBIAN_DEMO_PASSWORD")

CATEGORIAS = ["Elétrica", "Hidráulica", "Pintura", "Limpeza", "Jardinagem"]


def criar_usuario(cpf, nome, email, telefone):
    usuario, _ = Usuario.objects.get_or_create(
        e_mail=email,
        defaults={
            "cpf": cpf,
            "nome": nome,
            "telefone": telefone,
            "senha": make_password(SENHA_PADRAO),
        },
    )
    return usuario


class Command(BaseCommand):
    help = "Cria dados fictícios para testar o Urbian. Pode rodar mais de uma vez sem duplicar."

    def add_arguments(self, parser):
        parser.add_argument(
            "--sindico-email",
            help="E-mail de um síndico que já existe. Ele recebe os condomínios e as solicitações de exemplo.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if not SENHA_PADRAO:
            raise CommandError("Configure URBIAN_DEMO_PASSWORD no arquivo .env antes de criar os dados de exemplo.")
        # Categorias
        categorias = {nome: Categoria.objects.get_or_create(nome=nome)[0] for nome in CATEGORIAS}

        # Administrador
        admin_usuario = criar_usuario("000.000.000-01", "Admin Teste", "admin@urbian.test", "21900000001")
        Administrador.objects.get_or_create(usuario=admin_usuario)

        # Síndico (um existente, se o e-mail foi informado; senão, um fictício)
        email_sindico = options.get("sindico_email")
        if email_sindico:
            sindico = Sindico.objects.filter(usuario__e_mail=email_sindico).first()
            if sindico is None:
                raise CommandError(f"Não existe síndico com o e-mail {email_sindico}.")
        else:
            sindico_usuario = criar_usuario("000.000.000-02", "Carlos Souza", "sindico@urbian.test", "21900000002")
            sindico = Sindico.objects.get_or_create(usuario=sindico_usuario)[0]

        # Prestadores e as categorias em que atuam
        dados_prestadores = [
            ("000.000.000-03", "Marcos Lima", "marcos@urbian.test", "21900000003", "Zona Sul",
             ["Elétrica", "Hidráulica"]),
            ("000.000.000-04", "Ana Ribeiro", "ana@urbian.test", "21900000004", "Centro",
             ["Pintura", "Limpeza"]),
            ("000.000.000-05", "Paulo Mendes", "paulo@urbian.test", "21900000005", "Zona Norte",
             ["Jardinagem", "Limpeza"]),
        ]
        prestadores = {}
        for cpf, nome, email, telefone, regiao, nomes_categorias in dados_prestadores:
            usuario = criar_usuario(cpf, nome, email, telefone)
            prestador, _ = Prestador.objects.get_or_create(usuario=usuario, defaults={"regiao_atuacao": regiao})
            for nome_categoria in nomes_categorias:
                CategoriaPrestador.objects.get_or_create(prestador=prestador, categoria=categorias[nome_categoria])
            prestadores[nome.split()[0]] = prestador

        # Condomínios do síndico
        aurora, _ = Condominio.objects.get_or_create(
            cnpj="00.000.000/0001-01",
            defaults={"sindico": sindico, "nome": "Residencial Aurora", "cep": "20000-001",
                      "logradouro": "Rua das Flores", "numero": "100", "bairro": "Centro",
                      "cidade": "Rio de Janeiro", "estado": "RJ"},
        )
        bela_vista, _ = Condominio.objects.get_or_create(
            cnpj="00.000.000/0001-02",
            defaults={"sindico": sindico, "nome": "Edifício Bela Vista", "cep": "20000-002",
                      "logradouro": "Avenida do Mar", "numero": "250", "complemento": "Bloco B",
                      "bairro": "Copacabana", "cidade": "Rio de Janeiro", "estado": "RJ"},
        )

        hoje = timezone.localdate()

        # Solicitações de exemplo
        s1, _ = SolicitacaoServico.objects.get_or_create(
            condominio=aurora, titulo="Trocar lâmpadas do hall",
            defaults={"categoria": categorias["Elétrica"],
                      "descricao": "Várias lâmpadas queimadas no hall de entrada e na escada.",
                      "prazo_desejado": hoje + timedelta(days=15)},
        )
        s2, _ = SolicitacaoServico.objects.get_or_create(
            condominio=bela_vista, titulo="Pintura da fachada",
            defaults={"categoria": categorias["Pintura"],
                      "descricao": "Pintura completa da fachada do prédio, incluindo o muro.",
                      "prazo_desejado": hoje + timedelta(days=30)},
        )
        SolicitacaoServico.objects.get_or_create(
            condominio=bela_vista, titulo="Manutenção do jardim",
            defaults={"categoria": categorias["Jardinagem"],
                      "descricao": "Poda das árvores e manutenção mensal do jardim da entrada."},
        )
        s4, _ = SolicitacaoServico.objects.get_or_create(
            condominio=aurora, titulo="Vazamento na garagem",
            defaults={"categoria": categorias["Hidráulica"],
                      "descricao": "Vazamento no cano principal da garagem.",
                      "status": SolicitacaoServico.Status.CONCLUIDA},
        )

        # Orçamentos de exemplo
        Orcamento.objects.get_or_create(
            solicitacao=s1, prestador=prestadores["Marcos"],
            defaults={"valor": Decimal("450.00"), "prazo_dias": 3,
                      "descricao": "Troca de todas as lâmpadas por LED, com material incluso."},
        )
        Orcamento.objects.get_or_create(
            solicitacao=s2, prestador=prestadores["Ana"],
            defaults={"valor": Decimal("8200.00"), "prazo_dias": 20,
                      "descricao": "Pintura completa com tinta acrílica, andaime incluso."},
        )

        # Um serviço já concluído e avaliado (para testar as avaliações)
        orcamento_aceito, _ = Orcamento.objects.get_or_create(
            solicitacao=s4, prestador=prestadores["Marcos"],
            defaults={"valor": Decimal("1200.00"), "prazo_dias": 2,
                      "descricao": "Troca do trecho do cano e teste de pressão.",
                      "status": Orcamento.Status.ACEITO},
        )
        servico, _ = Servico.objects.get_or_create(
            orcamento=orcamento_aceito,
            defaults={"status": Servico.Status.CONCLUIDO, "data_conclusao": timezone.now()},
        )

        garantir_criterios_padrao()
        avaliacao, _ = Avaliacao.objects.get_or_create(
            servico=servico,
            defaults={"comentario": "Serviço rápido e bem feito."},
        )
        for criterio, nota in zip(CriterioAvaliacao.objects.all(), (5, 4, 5, 4, 5)):
            NotaAvaliacao.objects.get_or_create(avaliacao=avaliacao, criterio=criterio, defaults={"nota": nota})

        self.stdout.write(self.style.SUCCESS("Dados de exemplo criados."))
        self.stdout.write("  Administrador: admin@urbian.test")
        if not email_sindico:
            self.stdout.write("  Síndico:       sindico@urbian.test")
        self.stdout.write("  Prestadores:   marcos@urbian.test, ana@urbian.test, paulo@urbian.test")
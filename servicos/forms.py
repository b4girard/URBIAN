from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from condominios.models import Condominio, filtro_mandato_vigente
from usuarios.validators import validar_imagem

from .models import (
    Avaliacao,
    Categoria,
    ConfiguracaoAvaliacao,
    CriterioAvaliacao,
    NotaAvaliacao,
    Orcamento,
    SolicitacaoServico,
)

MAX_FOTOS_AVALIACAO = 3
TAMANHO_MAX_FOTO = 5 * 1024 * 1024


class SolicitacaoServicoForm(forms.ModelForm):
    class Meta:
        model = SolicitacaoServico
        fields = ["condominio", "categoria", "titulo", "descricao", "prazo_desejado"]
        labels = {
            "condominio": "Condomínio",
            "categoria": "Categoria do serviço",
            "titulo": "Título",
            "descricao": "Descreva o que precisa ser feito",
            "prazo_desejado": "Prazo desejado (opcional)",
        }
        widgets = {
            "condominio": forms.Select(attrs={"class": "form-control"}),
            "categoria": forms.Select(attrs={"class": "form-control"}),
            "titulo": forms.TextInput(attrs={"class": "form-control"}),
            "descricao": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "prazo_desejado": forms.DateInput(attrs={"class": "form-control", "type": "date"},
                                              format="%Y-%m-%d"),
        }

    def __init__(self, *args, sindico=None, prestador_destino=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.prestador_destino = prestador_destino

        # O síndico só enxerga (e só consegue escolher) os próprios condomínios
        self.fields["condominio"].queryset = (
            Condominio.objects.filter(filtro_mandato_vigente(), sindico=sindico).order_by("nome")
        )
        self.fields["condominio"].empty_label = "Selecione o condomínio"

        categorias = Categoria.objects.filter(ativa=True)
        if prestador_destino:
            categorias = categorias.filter(prestadores__prestador=prestador_destino)
        self.fields["categoria"].queryset = categorias
        self.fields["categoria"].empty_label = "Selecione a categoria"

    def clean_prazo_desejado(self):
        prazo = self.cleaned_data.get("prazo_desejado")
        if prazo and prazo < timezone.localdate():
            raise ValidationError("O prazo não pode estar no passado.")
        return prazo

    def save(self, commit=True):
        solicitacao = super().save(commit=False)
        solicitacao.prestador_destino = self.prestador_destino  # vem do servidor, nunca do formulário
        if commit:
            solicitacao.save()
        return solicitacao

MAX_FOTOS_SOLICITACAO = 5


class FotoSolicitacaoForm(forms.Form):
    imagem = forms.ImageField(label="Foto", validators=[validar_imagem])


def validar_fotos_solicitacao(arquivos):
    """Devolve a lista de erros das fotos enviadas (vazia se estiver tudo certo)."""
    if len(arquivos) > MAX_FOTOS_SOLICITACAO:
        return [f"Envie no máximo {MAX_FOTOS_SOLICITACAO} fotos."]

    erros = []
    for posicao, arquivo in enumerate(arquivos, start=1):
        form = FotoSolicitacaoForm(files={"imagem": arquivo})
        if not form.is_valid():
            erros.append(f"Foto {posicao}: " + " ".join(form.errors.get("imagem", [])))
    return erros

class CategoriasPrestadorForm(forms.Form):
    categorias = forms.ModelMultipleChoiceField(
        label="Categorias em que você atua",
        queryset=Categoria.objects.filter(ativa=True),
        widget=forms.CheckboxSelectMultiple,
        error_messages={"required": "Escolha pelo menos uma categoria."},
    )


class OrcamentoForm(forms.ModelForm):
    class Meta:
        model = Orcamento
        fields = ["valor", "prazo_dias", "descricao"]
        labels = {
            "valor": "Valor (R$)",
            "prazo_dias": "Prazo de execução (dias)",
            "descricao": "Detalhes do orçamento (opcional)",
        }
        widgets = {
            "valor": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0.01"}),
            "prazo_dias": forms.NumberInput(attrs={"class": "form-control", "min": "1"}),
            "descricao": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
        }

    def clean_valor(self):
        valor = self.cleaned_data.get("valor")
        if valor is not None and valor <= 0:
            raise ValidationError("O valor deve ser maior que zero.")
        return valor

    def clean_prazo_dias(self):
        prazo = self.cleaned_data.get("prazo_dias")
        if prazo is not None and prazo < 1:
            raise ValidationError("O prazo deve ser de pelo menos 1 dia.")
        return prazo



class AvaliacaoForm(forms.Form):
    """Formulário montado na hora, com os critérios ativos definidos pelo admin."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.criterios = list(CriterioAvaliacao.objects.filter(ativo=True))
        for criterio in self.criterios:
            self.fields[f"criterio_{criterio.pk}"] = forms.TypedChoiceField(
                label=criterio.nome,
                choices=[(i, str(i)) for i in range(1, 6)],
                coerce=int,
                widget=forms.RadioSelect,
                error_messages={"required": "Escolha uma nota de 1 a 5."},
            )
        config = ConfiguracaoAvaliacao.obter()
        self.permite_fotos = config.permitir_fotos
        if config.pedir_comentario:
            self.fields["comentario"] = forms.CharField(
                label="Comentário (opcional)",
                required=False,
                widget=forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            )

    def save(self, servico):
        avaliacao = Avaliacao.objects.create(servico=servico, comentario=self.cleaned_data.get("comentario", ""))
        for criterio in self.criterios:
            NotaAvaliacao.objects.create(avaliacao=avaliacao, criterio=criterio,
                                         nota=self.cleaned_data[f"criterio_{criterio.pk}"])
        return avaliacao



def validar_fotos_avaliacao(arquivos):
    erros = []
    if len(arquivos) > MAX_FOTOS_AVALIACAO:
        erros.append(f"Envie no máximo {MAX_FOTOS_AVALIACAO} fotos.")
    campo = forms.ImageField()
    for posicao, arquivo in enumerate(arquivos, start=1):
        if arquivo.size > TAMANHO_MAX_FOTO:
            erros.append(f"Foto {posicao}: o tamanho máximo é 5 MB.")
            continue
        try:
            campo.clean(arquivo)
        except ValidationError as erro:
            erros.append(f"Foto {posicao}: " + " ".join(erro.messages))
    return erros
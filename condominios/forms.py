from datetime import timedelta

from django import forms
from django.utils import timezone

from usuarios.models import Sindico
from usuarios.validators import validar_imagem

from .models import Condominio, FotoCondominio


class CondominioForm(forms.ModelForm):
    sindico = forms.ModelChoiceField(
        label="Síndico responsável",
        queryset=Sindico.objects.select_related("usuario"),
        widget=forms.Select(attrs={"class": "form-control"})
    )

    class Meta:
        model = Condominio
        fields = ["sindico", "cnpj", "nome", "cep", "logradouro", "numero", "complemento",
                  "bairro", "cidade", "estado", "mandato_inicio", "mandato_fim"]
        labels = {
            "cnpj": "CNPJ",
            "nome": "Nome do condomínio",
            "cep": "CEP",
            "logradouro": "Logradouro",
            "numero": "Número",
            "complemento": "Complemento",
            "bairro": "Bairro",
            "cidade": "Cidade",
            "estado": "Estado",
            "mandato_inicio": "Início do mandato",
            "mandato_fim": "Fim do mandato",
        }
        widgets = {
            "cnpj": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "00.000.000/0000-00",
                "maxlength": "14",
                "inputmode": "numeric",
                "autocomplete": "off",
            }),
            "nome": forms.TextInput(attrs={"class": "form-control"}),
            "cep": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "00000-000",
                "maxlength": "8",
                "inputmode": "numeric",
                "autocomplete": "off",
            }),
            "logradouro": forms.TextInput(attrs={"class": "form-control"}),
            "numero": forms.TextInput(attrs={"class": "form-control"}),
            "complemento": forms.TextInput(attrs={"class": "form-control"}),
            "bairro": forms.TextInput(attrs={"class": "form-control"}),
            "cidade": forms.TextInput(attrs={"class": "form-control"}),
            "estado": forms.TextInput(attrs={"class": "form-control", "placeholder": "AA", "maxlength": "2"}),
            "mandato_inicio": forms.DateInput(attrs={"type": "date", "class": "form-control"}, format="%Y-%m-%d"),
            "mandato_fim": forms.DateInput(attrs={"type": "date", "class": "form-control"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            hoje = timezone.localdate()
            self.fields["mandato_inicio"].initial = hoje
            self.fields["mandato_fim"].initial = hoje + timedelta(days=365)

    def clean(self):
        dados = super().clean()
        inicio, fim = dados.get("mandato_inicio"), dados.get("mandato_fim")
        if inicio and fim and fim <= inicio:
            self.add_error("mandato_fim", "O fim do mandato deve ser depois do início.")
        return dados


CAMPOS_EDITAVEIS_SINDICO = ["nome", "cep", "logradouro", "numero", "complemento",
                            "bairro", "cidade", "estado"]


class CondominioSindicoForm(forms.ModelForm):

    class Meta:
        model = Condominio
        fields = CAMPOS_EDITAVEIS_SINDICO
        labels = {c: CondominioForm.Meta.labels[c] for c in CAMPOS_EDITAVEIS_SINDICO}
        widgets = {c: CondominioForm.Meta.widgets[c] for c in CAMPOS_EDITAVEIS_SINDICO}


class FotoPrincipalCondominioForm(forms.ModelForm):
    foto_principal = forms.ImageField(
        label="Foto principal",
        validators=[validar_imagem],
        widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"})
    )

    class Meta:
        model = Condominio
        fields = ["foto_principal"]


class FotoCarrosselCondominioForm(forms.ModelForm):
    imagem = forms.ImageField(label="Foto", validators=[validar_imagem])

    class Meta:
        model = FotoCondominio
        fields = ["imagem"]
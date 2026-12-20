from django import forms
from django.contrib.auth.hashers import check_password

from .models import Usuario
from .validators import validar_imagem


class LoginForm(forms.Form):
    email = forms.EmailField(
        label="E-mail"
    )

    senha = forms.CharField(
        label="Senha",
        widget=forms.PasswordInput
    )


class CadastroForm(forms.ModelForm):
    TIPO_USUARIO_CHOICES = [
        ("administrador", "Administrador"),
        ("prestador", "Prestador"),
        ("sindico", "Síndico"),
    ]

    tipo_usuario = forms.ChoiceField(
        label="Tipo de usuário",
        choices=TIPO_USUARIO_CHOICES,
        widget=forms.Select(attrs={"class": "form-control", "id": "id_tipo_usuario"})
    )

    regiao_atuacao = forms.CharField(
        label="Região de atuação",
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "id": "id_regiao_atuacao"})
    )

    class Meta:
        model = Usuario
        fields = ["cpf", "nome", "e_mail", "telefone"]
        labels = {
            "cpf": "CPF",
            "nome": "Nome",
            "e_mail": "E-mail",
            "telefone": "Telefone",
        }

        widgets = {
            "cpf": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "000.000.000-00",
                "maxlength": "14",
                "inputmode": "numeric",
                "autocomplete": "off",
            }),
            "nome": forms.TextInput(attrs={"class": "form-control"}),
            "e_mail": forms.EmailInput(attrs={"class": "form-control"}),
            "telefone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "(00) 00000-0000",
                "maxlength": "11",
                "inputmode": "numeric",
                "autocomplete": "off",
            }),
        }


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.order_fields([
            "tipo_usuario",
            "cpf",
            "nome",
            "e_mail",
            "telefone"
        ])

    def clean(self):
        cleaned_data = super().clean()
        tipo_usuario = cleaned_data.get("tipo_usuario")
        regiao_atuacao = cleaned_data.get("regiao_atuacao")

        if tipo_usuario == "prestador" and not regiao_atuacao:
            self.add_error("regiao_atuacao", "Informe a região de atuação.")

        return cleaned_data


# Editar administrador
class EditarPerfilForm(forms.ModelForm):
    class Meta:
        model = Usuario
        fields = ["nome", "e_mail", "telefone"]
        labels = {
            "nome": "Nome completo",
            "e_mail": "E-mail",
            "telefone": "Telefone",
        }
        widgets = {
            "nome": forms.TextInput(attrs={"class": "form-control"}),
            "e_mail": forms.EmailInput(attrs={"class": "form-control"}),
            "telefone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "(00) 00000-0000",
                "maxlength": "11",
                "inputmode": "numeric",
                "autocomplete": "off",
            }),
        }


# Editar outros usuarios
class EditarUsuarioForm(forms.ModelForm):
    regiao_atuacao = forms.CharField(
        label="Região de atuação",
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "id": "id_regiao_atuacao"})
    )

    class Meta:
        model = Usuario
        fields = ["nome", "cpf", "e_mail", "telefone"]
        labels = {
            "nome": "Nome completo",
            "cpf": "CPF",
            "e_mail": "E-mail",
            "telefone": "Telefone",
        }
        widgets = {
            "nome": forms.TextInput(attrs={"class": "form-control"}),
            "cpf": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "000.000.000-00",
                "maxlength": "14",
                "inputmode": "numeric",
                "autocomplete": "off",
            }),
            "e_mail": forms.EmailInput(attrs={"class": "form-control"}),
            "telefone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "(00) 00000-0000",
                "maxlength": "11",
                "inputmode": "numeric",
                "autocomplete": "off",
            }), }


class AlterarSenhaForm(forms.Form):
    senha_atual = forms.CharField(
        label="Senha atual",
        widget=forms.PasswordInput(attrs={"class": "form-control"})
    )
    nova_senha = forms.CharField(
        label="Nova senha",
        widget=forms.PasswordInput(attrs={"class": "form-control"})
    )
    confirmar_nova_senha = forms.CharField(
        label="Confirmar nova senha",
        widget=forms.PasswordInput(attrs={"class": "form-control"})
    )

    def __init__(self, *args, usuario=None, **kwargs):
        self.usuario = usuario
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        senha_atual = cleaned_data.get("senha_atual")
        nova_senha = cleaned_data.get("nova_senha")
        confirmar_nova_senha = cleaned_data.get("confirmar_nova_senha")

        if senha_atual and self.usuario and not check_password(senha_atual, self.usuario.senha):
            self.add_error("senha_atual", "Senha atual incorreta.")

        if nova_senha and confirmar_nova_senha and nova_senha != confirmar_nova_senha:
            self.add_error("confirmar_nova_senha", "As senhas não coincidem.")

        return cleaned_data


class EsqueciSenhaForm(forms.Form):
    email = forms.EmailField(
        label="E-mail",
        widget=forms.EmailInput(attrs={"class": "login-field__input", "placeholder": "E-mail"})
    )


class RedefinirSenhaForm(forms.Form):
    nova_senha = forms.CharField(
        label="Nova senha",
        widget=forms.PasswordInput(attrs={"class": "login-field__input", "placeholder": "Nova senha"})
    )
    confirmar_nova_senha = forms.CharField(
        label="Confirmar nova senha",
        widget=forms.PasswordInput(attrs={"class": "login-field__input", "placeholder": "Confirmar nova senha"})
    )

    def clean(self):
        cleaned_data = super().clean()
        nova_senha = cleaned_data.get("nova_senha")
        confirmar_nova_senha = cleaned_data.get("confirmar_nova_senha")

        if nova_senha and confirmar_nova_senha and nova_senha != confirmar_nova_senha:
            self.add_error("confirmar_nova_senha", "As senhas não coincidem.")

        return cleaned_data

class FotoPerfilForm(forms.ModelForm):
    foto = forms.ImageField(
        label="Foto de perfil",
        validators=[validar_imagem],
        widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"})
    )

    class Meta:
        model = Usuario
        fields = ["foto"]

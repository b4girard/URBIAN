from django.contrib.auth.tokens import PasswordResetTokenGenerator


class TokenRecuperacaoSenha(PasswordResetTokenGenerator):
    def _make_hash_value(self, usuario, timestamp):
        return f"{usuario.pk}{usuario.senha}{usuario.ativo}{timestamp}"


gerador_token = TokenRecuperacaoSenha()

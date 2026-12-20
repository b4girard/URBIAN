from django.core.exceptions import ValidationError

TAMANHO_MAXIMO_MB = 5
FORMATOS_PERMITIDOS = {"image/jpeg", "image/png", "image/webp"}


def validar_imagem(arquivo):
    """Aceita só JPG, PNG ou WEBP de até 5 MB (rodado depois do ImageField confirmar que é imagem)."""
    if arquivo is None:
        return

    if hasattr(arquivo, "size") and arquivo.size > TAMANHO_MAXIMO_MB * 1024 * 1024:
        raise ValidationError(f"A imagem deve ter no máximo {TAMANHO_MAXIMO_MB} MB.")

    tipo = getattr(arquivo, "content_type", None)
    if tipo is not None and tipo not in FORMATOS_PERMITIDOS:
        raise ValidationError("Envie uma imagem JPG, PNG ou WEBP.")
from django.db.models import Avg, F, Q

from usuarios.models import Prestador

from .models import Categoria, CategoriaPrestador


def prestadores_ranqueados(q="", categoria_id="", regiao=""):
    """Prestadores ativos, dos mais bem avaliados para os menos.
    A nota média serve só para ordenar: ela nunca é exibida."""
    prestadores = (Prestador.objects
                   .filter(usuario__excluido=False, usuario__ativo=True)
                   .select_related("usuario")
                   .prefetch_related("categorias__categoria")
                   .annotate(media=Avg("orcamentos__servico__avaliacao__notas__nota")))

    if q:
        por_categoria = CategoriaPrestador.objects.filter(categoria__nome__icontains=q).values("prestador_id")
        prestadores = prestadores.filter(Q(usuario__nome__icontains=q) | Q(pk__in=por_categoria))
    if categoria_id and str(categoria_id).isdigit():
        prestadores = prestadores.filter(
            pk__in=CategoriaPrestador.objects.filter(categoria_id=categoria_id).values("prestador_id"))
    if regiao:
        prestadores = prestadores.filter(regiao_atuacao__iexact=regiao)

    return prestadores.order_by(F("media").desc(nulls_last=True), "usuario__nome")


def categorias_ativas():
    return Categoria.objects.filter(ativa=True)


def regioes_disponiveis():
    return (Prestador.objects
            .filter(usuario__excluido=False, usuario__ativo=True)
            .exclude(regiao_atuacao__isnull=True).exclude(regiao_atuacao="")
            .values_list("regiao_atuacao", flat=True)
            .distinct().order_by("regiao_atuacao"))
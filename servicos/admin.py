from django.contrib import admin

from .models import (
    Avaliacao,
    Categoria,
    CategoriaPrestador,
    ConfiguracaoAvaliacao,
    CriterioAvaliacao,
    FotoAvaliacao,
    FotoSolicitacao,
    NotaAvaliacao,
    Orcamento,
    Servico,
    SolicitacaoServico,
)

# Register your models here.




@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nome", "ativa")
    list_editable = ("ativa",)


admin.site.register(CategoriaPrestador)
admin.site.register(SolicitacaoServico)
admin.site.register(Orcamento)
admin.site.register(Servico)
admin.site.register(Avaliacao)
admin.site.register(FotoSolicitacao)
admin.site.register(CriterioAvaliacao)
admin.site.register(ConfiguracaoAvaliacao)
admin.site.register(NotaAvaliacao)
admin.site.register(FotoAvaliacao)

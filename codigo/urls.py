
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from chat import views as chat_views
from condominios import views as condominios_views
from servicos import views as servicos_views
from usuarios import views as usuarios_views


urlpatterns = [
    path('', usuarios_views.home_view,
         name='home'),
    path('login/', usuarios_views.login_view,
         name='login'),
    path('logout/', usuarios_views.logout_view,
         name='logout'),

    path('perfil/editar/', usuarios_views.editar_perfil_view,
         name='editar_perfil'),
    path('perfil/senha/', usuarios_views.alterar_senha_view,
         name='alterar_senha'),
    path('esqueci-senha/', usuarios_views.esqueci_senha_view,
         name='esqueci_senha'),
    path('redefinir-senha/<uidb64>/<token>/', usuarios_views.redefinir_senha_view,
         name='redefinir_senha'),
    path('foto-perfil/', usuarios_views.alterar_foto_perfil_view,
         name='alterar_foto_perfil'),
    path('foto-perfil/remover/', usuarios_views.remover_foto_perfil_view,
         name='remover_foto_perfil'),

    path('chat/servico/<int:servico_id>/', chat_views.conversa_view,
         name='chat_conversa'),
    path('chat/conversas/', chat_views.lista_view,
         name='chat_lista'),
    path('chat/servico/<int:servico_id>/sindico/', chat_views.perfil_sindico_view,
         name='chat_perfil_sindico'),

    path('agenda/', include('agenda.urls')),

    # ADMINISTRADOR
    path('portal-adm/', usuarios_views.portal_adm_dashboard_view,
         name='portal_adm'),
    path('portal-adm/cadastro/', usuarios_views.cadastro_usuario_view,
         name='cadastro_usuario'),
    path('portal-adm/usuario/<int:usuario_id>/editar/', usuarios_views.editar_usuario_view,
         name='editar_usuario'),
    path('portal-adm/usuario/<int:usuario_id>/alternar-status/', usuarios_views.alternar_status_usuario_view,
         name='alternar_status_usuario'),
    path('portal-adm/usuario/<int:usuario_id>/excluir/', usuarios_views.excluir_usuario_view,
         name='excluir_usuario'),
    path('portal-adm/usuario/<int:usuario_id>/restaurar/', usuarios_views.restaurar_usuario_view,
         name='restaurar_usuario'),
    path('portal-adm/usuario/<int:usuario_id>/', usuarios_views.usuario_detalhe_view,
         name='ver_usuario'),

    path('portal-adm/cadastro-condominio/', condominios_views.cadastro_condominio_view,
         name='cadastro_condominio'),
    path('portal-adm/condominio/<int:condominio_id>/editar/', condominios_views.editar_condominio_view,
         name='editar_condominio'),
    path('portal-adm/condominio/<int:condominio_id>/mandato/', condominios_views.gerenciar_mandato_view,
         name='gerenciar_mandato'),

    path('portal-adm/categorias/', servicos_views.categorias_admin_view,
         name='adm_categorias'),
    path('portal-adm/modelo-avaliacao/', servicos_views.modelo_avaliacao_view,
         name='adm_modelo_avaliacao'),

    path('admin/', admin.site.urls),

    # SÍNDICO
    path('portal-sindico/', condominios_views.portal_sindico_view,
         name='portal_sindico'),
    path('portal-sindico/condominio/<int:condominio_id>/foto-principal/',
         condominios_views.sindico_foto_principal_view,
         name='sindico_foto_principal'),
    path('portal-sindico/condominio/<int:condominio_id>/foto-principal/remover/',
         condominios_views.sindico_remover_foto_principal_view,
         name='sindico_remover_foto_principal'),
    path('portal-sindico/condominio/<int:condominio_id>/carrossel/adicionar/',
         condominios_views.sindico_adicionar_fotos_carrossel_view,
         name='sindico_adicionar_fotos_carrossel'),
    path('portal-sindico/condominio/<int:condominio_id>/carrossel/<int:foto_id>/remover/',
         condominios_views.sindico_remover_foto_carrossel_view,
         name='sindico_remover_foto_carrossel'),
    path('portal-sindico/condominio/<int:condominio_id>/editar/',
         condominios_views.sindico_editar_condominio_view,
         name='sindico_editar_condominio'),

    path('portal-sindico/solicitacao/nova/', servicos_views.criar_solicitacao_view,
         name='sindico_criar_solicitacao'),
    path('portal-sindico/solicitacao/<int:solicitacao_id>/', servicos_views.detalhe_solicitacao_view,
         name='sindico_detalhe_solicitacao'),
    path('portal-sindico/orcamento/<int:orcamento_id>/responder/', servicos_views.responder_orcamento_view,
         name='sindico_responder_orcamento'),
    path('portal-sindico/servico/<int:servico_id>/avaliar/', servicos_views.avaliar_servico_view,
         name='sindico_avaliar_servico'),
    path('portal-sindico/servico/<int:servico_id>/conclusao/', servicos_views.responder_conclusao_view,
         name='sindico_responder_conclusao'),

    path('portal-sindico/prestadores/', servicos_views.pesquisar_prestadores_view,
         name='sindico_prestadores'),
    path('portal-sindico/prestadores/<int:prestador_id>/', servicos_views.perfil_prestador_view,
         name='sindico_perfil_prestador'),
    path('portal-sindico/prestadores/<int:prestador_id>/favoritar/', servicos_views.alternar_favorito_view,
         name='sindico_favoritar'),
    path('portal-sindico/prestadores/<int:prestador_id>/solicitar/', servicos_views.solicitar_a_prestador_view,
         name='sindico_solicitar_prestador'),
    path('portal-sindico/favoritos/', servicos_views.favoritos_view,
         name='sindico_favoritos'),

    # PRESTADOR
    path('portal-prestador/', servicos_views.portal_prestador_view,
         name='portal_prestador'),
    path('portal-prestador/categorias/', servicos_views.atualizar_categorias_view,
         name='prestador_categorias'),
    path('portal-prestador/solicitacao/<int:solicitacao_id>/', servicos_views.detalhe_solicitacao_prestador_view,
         name='prestador_detalhe_solicitacao'),
    path('portal-prestador/solicitacao/<int:solicitacao_id>/orcamento/', servicos_views.enviar_orcamento_view,
         name='prestador_enviar_orcamento'),
    path('portal-prestador/servico/<int:servico_id>/concluir/', servicos_views.concluir_servico_view,
         name='prestador_concluir_servico'),
]


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

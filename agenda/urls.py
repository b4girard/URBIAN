from django.urls import path

from . import views

urlpatterns = [
    path("calendario/", views.calendario_view, name="agenda_calendario"),
    path("servico/<int:servico_id>/propor/", views.propor_view, name="agenda_propor"),
    path("proposta/<int:proposta_id>/escolher/", views.escolher_view, name="agenda_escolher"),
    path("proposta/<int:proposta_id>/recusar/", views.recusar_view, name="agenda_recusar"),
    path("proposta/<int:proposta_id>/cancelar/", views.cancelar_view, name="agenda_cancelar"),
    path("proposta/<int:proposta_id>/cartao/", views.cartao_view, name="agenda_cartao"),
]
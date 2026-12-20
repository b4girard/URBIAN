PORTAIS = {
    "administrador": {
        "rotulo": "Administrador",
        "url": "portal_adm",
        "template": "portal/adm/dashboard.html",
        "contexto": "usuarios.views.contexto_admin",
    },
    "sindico": {
        "rotulo": "Síndico",
        "url": "portal_sindico",
        "template": "portal/sindico/dashboard.html",
        "contexto": "condominios.views.contexto_portal_sindico",
    },
    "prestador": {
        "rotulo": "Prestador",
        "url": "portal_prestador",
        "template": "portal/prestador/dashboard.html",
        "contexto": "servicos.views.contexto_portal_prestador",
    },
}
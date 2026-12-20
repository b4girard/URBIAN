function abrirModalConfirmacao({ titulo, texto, aoConfirmar }) {
    const overlay = document.getElementById("app-modal");
    const btnConfirmar = document.getElementById("app-modal-confirmar");
    const btnCancelar = document.getElementById("app-modal-cancelar");

    document.getElementById("app-modal-titulo").textContent = titulo;
    document.getElementById("app-modal-texto").textContent = texto;

    overlay.classList.add("is-open");

    function fechar() {
        overlay.classList.remove("is-open");
        btnConfirmar.removeEventListener("click", onConfirmar);
        btnCancelar.removeEventListener("click", fechar);
    }

    function onConfirmar() {
        fechar();
        aoConfirmar();
    }

    btnConfirmar.addEventListener("click", onConfirmar);
    btnCancelar.addEventListener("click", fechar);
}


function abrirModalInfo({ titulo, texto, aoFechar }) {
    const overlay = document.getElementById("app-modal");
    const btnConfirmar = document.getElementById("app-modal-confirmar");
    const btnCancelar = document.getElementById("app-modal-cancelar");

    document.getElementById("app-modal-titulo").textContent = titulo;
    document.getElementById("app-modal-texto").textContent = texto;

    btnCancelar.style.display = "none";
    btnConfirmar.textContent = "OK";

    overlay.classList.add("is-open");

    function fechar() {
        overlay.classList.remove("is-open");
        btnConfirmar.removeEventListener("click", fechar);

        btnCancelar.style.display = "";
        btnConfirmar.textContent = "Confirmar";

        if (aoFechar) {
            aoFechar();
        }
    }

    btnConfirmar.addEventListener("click", fechar);
}


// Abre o modal de confirmação ao clicar no botão de logout
document.addEventListener("click", function (e) {
    const botaoLogout = e.target.closest("#btn-logout");

    if (botaoLogout) {
        abrirModalConfirmacao({
            titulo: "Sair",
            texto: "Tem certeza que deseja sair?",
            aoConfirmar: () => {
                window.location.href = botaoLogout.dataset.logoutUrl;
            }
        });
    }
});


// Abre o modal de confirmação em formulários que solicitam confirmação
document.addEventListener("submit", function (e) {
    const form = e.target;

    if (form.dataset.confirmar !== "true") return;

    e.preventDefault();

    abrirModalConfirmacao({
        titulo: form.dataset.confirmarTitulo || "Confirmar ação",
        texto: form.dataset.confirmarTexto || "Tem certeza?",
        aoConfirmar: () => {
            form.dataset.confirmar = "false";
            form.submit();
        }
    });
});


// Exibe sequencialmente as mensagens enviadas pelo Django
document.addEventListener("DOMContentLoaded", function () {
    const mensagens = document.querySelectorAll(".django-message");

    let indice = 0;

    function exibirProximaMensagem() {
        if (indice >= mensagens.length) return;

        const mensagem = mensagens[indice];
        indice++;

        abrirModalInfo({
            titulo: mensagem.dataset.tags.includes("error") ? "Ops!" : "Sucesso",
            texto: mensagem.dataset.text,
            aoFechar: exibirProximaMensagem
        });
    }

    exibirProximaMensagem();
});

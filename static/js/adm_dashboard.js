document.addEventListener("DOMContentLoaded", function () {

    const navItems = document.querySelectorAll(".portal__nav-item");
    const panels = document.querySelectorAll(".panel");

    navItems.forEach((btn) => {
        btn.addEventListener("click", () => {
            if (btn.dataset.recarregar) {
                window.location.href = btn.dataset.recarregar;
                return;
            }

            navItems.forEach((b) => b.classList.remove("is-active"));
            panels.forEach((p) => p.classList.remove("is-active"));

            btn.classList.add("is-active");

            const painel = document.getElementById("tab-" + btn.dataset.tab);

            if (painel) {
                painel.classList.add("is-active");
            }
        });
    });

    const tipoUsuario = document.getElementById("id_tipo_usuario");
    const grupoRegiao = document.getElementById("grupo_regiao_atuacao");

    function atualizarRegiao() {
        if (!tipoUsuario || !grupoRegiao) return;

        grupoRegiao.style.display =
            tipoUsuario.value === "prestador" ? "block" : "none";
    }

    if (tipoUsuario && grupoRegiao) {
        tipoUsuario.addEventListener("change", atualizarRegiao);
        atualizarRegiao();
    }

    const profileToggle = document.getElementById("profile-menu-toggle");
    const profileMenu = document.getElementById("profile-menu");

    if (profileToggle && profileMenu) {
        profileToggle.addEventListener("click", function (event) {
            event.stopPropagation();

            const aberto = !profileMenu.hidden;
            profileMenu.hidden = aberto;

            profileToggle.setAttribute("aria-expanded", String(!aberto));
        });

        document.addEventListener("click", function (event) {
            if (!profileMenu.contains(event.target) &&
                !profileToggle.contains(event.target)) {

                profileMenu.hidden = true;
                profileToggle.setAttribute("aria-expanded", "false");
            }
        });

        document.addEventListener("keydown", function (event) {
            if (event.key === "Escape") {
                profileMenu.hidden = true;
                profileToggle.setAttribute("aria-expanded", "false");
            }
        });
    }
});
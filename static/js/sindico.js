document.addEventListener("DOMContentLoaded", function () {

    const todosItens = document.querySelectorAll(".portal__nav-item");
    const navItems = document.querySelectorAll(".portal__nav-item[data-tab]");
    const panels = document.querySelectorAll(".panel");

    navItems.forEach((btn) => {
        btn.addEventListener("click", () => {

            todosItens.forEach((item) => {
                item.classList.remove("is-active");
            });

            panels.forEach((panel) => {
                panel.classList.remove("is-active");
            });

            btn.classList.add("is-active");

            const painel = document.getElementById("tab-" + btn.dataset.tab);

            if (painel) {
                painel.classList.add("is-active");
            }
        });
    });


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

            if (
                !profileMenu.contains(event.target) &&
                !profileToggle.contains(event.target)
            ) {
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
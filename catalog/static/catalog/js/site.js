document.addEventListener("DOMContentLoaded", () => {
    const menuButton = document.querySelector(".menu-button");
    const navigation = document.querySelector(".site-nav");

    if (menuButton && navigation) {
        menuButton.addEventListener("click", () => {
            const isOpen = menuButton.getAttribute("aria-expanded") === "true";
            menuButton.setAttribute("aria-expanded", String(!isOpen));
            navigation.classList.toggle("is-open", !isOpen);
        });
    }

    document.querySelectorAll("[data-gallery]").forEach((gallery) => {
        const mainImage = gallery.querySelector("[data-gallery-main]");
        if (!mainImage) return;

        gallery.querySelectorAll("[data-gallery-thumb]").forEach((button) => {
            button.addEventListener("click", () => {
                mainImage.src = button.dataset.src;
                mainImage.alt = button.dataset.alt;
                gallery.querySelectorAll("[data-gallery-thumb]").forEach((item) => {
                    item.classList.remove("is-active");
                    item.setAttribute("aria-pressed", "false");
                });
                button.classList.add("is-active");
                button.setAttribute("aria-pressed", "true");
            });
        });
    });
});

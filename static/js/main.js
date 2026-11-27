const toggle = document.querySelector(".menu-toggle");
const nav = document.querySelector("#main-nav");
if (toggle && nav) {
  toggle.addEventListener("click", () => {
    const opened = nav.classList.toggle("is-open");
    toggle.setAttribute("aria-expanded", String(opened));
  });
}

// Панель фильтров каталога на экранах уже 1200 px
const filtersForm = document.querySelector("#filters");
const filtersToggle = document.querySelector(".filters-toggle");
if (filtersForm && filtersToggle) {
  filtersToggle.addEventListener("click", () => {
    const opened = filtersForm.classList.toggle("is-open");
    filtersToggle.setAttribute("aria-expanded", String(opened));
  });
}

// Переключатель светлой и тёмной темы
const themeButton = document.querySelector(".theme-toggle");
if (themeButton) {
  const root = document.documentElement;
  const isDark = () => {
    const set = root.getAttribute("data-theme");
    return set ? set === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
  };
  const sync = () => themeButton.setAttribute("aria-pressed", String(isDark()));
  sync();
  themeButton.addEventListener("click", () => {
    const next = isDark() ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("wildcamp-theme", next); } catch (e) { /* не сохраняем */ }
    sync();
  });
}

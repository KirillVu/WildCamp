// Выставляет тему оформления до отрисовки страницы, чтобы не было «мигания».
// Порядок: сохранённый выбор пользователя, иначе системная настройка устройства.
(function () {
  try {
    var saved = localStorage.getItem("wildcamp-theme");
    if (saved === "dark" || saved === "light") document.documentElement.setAttribute("data-theme", saved);
  } catch (e) { /* хранилище недоступно — остаётся тема по умолчанию */ }
})();

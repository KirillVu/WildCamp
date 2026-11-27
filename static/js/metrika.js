// Подключение счётчика Яндекс Метрики. Номер счётчика берётся из атрибута data-id,
// поэтому на странице не нужны встроенные скрипты (это разрешено политикой CSP).
(function () {
  var script = document.currentScript;
  var id = script && script.dataset.id;
  if (!id) return;
  window.ym = window.ym || function () { (window.ym.a = window.ym.a || []).push(arguments); };
  window.ym.l = 1 * new Date();
  var tag = document.createElement("script");
  tag.async = true;
  tag.src = "https://mc.yandex.ru/metrika/tag.js";
  document.head.appendChild(tag);
  window.ym(Number(id), "init", { clickmap: true, trackLinks: true, accurateTrackBounce: true });
})();

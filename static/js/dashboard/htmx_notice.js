// DASH-03a: ajustes de htmx y avisos del dashboard (partials/htmx.html).
//
// Si una acción falla, htmx no cambia nada en la pantalla; aquí se explica por qué.
(function () {
  // Corre antes de que htmx arranque (DOMContentLoaded). Sin eval ni <style> propio.
  Object.assign(window.htmx.config, {
    allowEval: false,
    includeIndicatorStyles: false,
    historyEnabled: false,
    timeout: 15000,
  });

  const status = document.getElementById('htmx-status');
  const box = document.getElementById('htmx-error');
  const text = box.querySelector('[data-error-text]');
  const reload = box.querySelector('[data-error-reload]');

  const OFFLINE = 'No se guardó: revisa tu conexión e inténtalo de nuevo.';
  const EXPIRED = 'No se guardó: tu sesión terminó. Recarga para entrar de nuevo.';

  function fail(message, canReload) {
    // Un <dialog> modal taparía el aviso y no dejaría tocarlo.
    document.querySelectorAll('dialog[open]').forEach((dialog) => dialog.close());
    status.textContent = '';
    text.textContent = message;
    reload.hidden = !canReload;
    box.hidden = false;
  }

  reload.addEventListener('click', () => window.location.reload());
  box.querySelector('[data-error-close]').addEventListener('click', () => { box.hidden = true; });

  // Una respuesta puede traer un <dialog data-reopen="id"> que reemplaza al que estaba abierto;
  // al cerrarlo, el foco vuelve al elemento con ese id.
  document.addEventListener('htmx:load', (event) => {
    const dialog = event.detail.elt.querySelector('dialog[data-reopen]');
    if (!dialog) return;
    const opener = document.getElementById(dialog.dataset.reopen);
    if (opener) opener.focus({ preventScroll: true });
    dialog.showModal();
  });

  document.addEventListener('dash:done', (event) => {
    box.hidden = true;
    status.textContent = event.detail.value;
  });
  document.addEventListener('htmx:sendError', () => fail(OFFLINE, false));
  document.addEventListener('htmx:timeout', () => fail(OFFLINE, false));

  document.addEventListener('htmx:beforeSwap', (event) => {
    const { xhr, pathInfo } = event.detail;
    // Con la sesión vencida el servidor redirige al login y el navegador lo sigue solo:
    // llega un 200 con la página de login, que no debe entrar en la lista.
    const sent = new URL(pathInfo.requestPath, window.location.href).pathname;
    if (xhr.responseURL && new URL(xhr.responseURL).pathname !== sent) {
      event.detail.shouldSwap = false;
      fail(EXPIRED, true);
    } else if (xhr.status === 403) {
      fail('No se guardó: no tienes permiso o tu sesión cambió. Recarga la página.', true);
    } else if (xhr.status === 404) {
      fail('No se guardó: ese elemento ya no existe. Recarga la página.', true);
    } else if (xhr.status >= 400) {
      fail('No se guardó por un problema del sitio. Inténtalo de nuevo.', false);
    }
  });
}());

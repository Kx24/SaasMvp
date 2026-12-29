// DASH-12b: formularios de edición del dashboard (<form data-save-form>).
//
// - Muestra "Sin guardar" cuando algo cambió de verdad (si se deshace, desaparece).
// - Al guardar: "Guardando…" y botón bloqueado, para no enviar dos veces.
// - Al salir con cambios, pregunta. Los enlaces se interceptan a mano porque Safari en
//   iPhone no respeta beforeunload; beforeunload cubre cerrar la pestaña en escritorio.
(function () {
  const form = document.querySelector('form[data-save-form]');
  if (!form) return;
  const bar = form.querySelector('[data-save-bar]');
  const status = bar.querySelector('[data-save-status]');
  const button = bar.querySelector('button[type="submit"]');
  const label = button.querySelector('[data-save-label]');
  const idleLabel = label.textContent;
  const dialog = document.getElementById('leave-dialog');

  const snapshot = () => JSON.stringify(Array.from(new FormData(form).entries())
    .filter(([name]) => name !== 'csrfmiddlewaretoken')
    .map(([name, value]) => [name, value instanceof File ? `${value.name}:${value.size}` : value]));

  let initial = snapshot();
  let leaving = false;
  let pending = null; // qué hacer si elige "Salir sin guardar"

  // El servidor devolvió el formulario con errores: lo escrito todavía no se guardó.
  const isDirty = () => form.hasAttribute('data-unsaved') || snapshot() !== initial;
  const refresh = () => status.classList.toggle('invisible', !isDirty());

  form.addEventListener('input', refresh);
  form.addEventListener('change', refresh);
  refresh();

  form.addEventListener('submit', (event) => {
    if (leaving) { event.preventDefault(); return; }
    leaving = true;
    button.disabled = true;
    button.setAttribute('aria-busy', 'true');
    label.textContent = 'Guardando…';
  });

  // Volver con "Atrás" puede restaurar la página tal como quedó al enviar.
  window.addEventListener('pageshow', (event) => {
    if (!event.persisted) return;
    leaving = false;
    button.disabled = false;
    button.removeAttribute('aria-busy');
    label.textContent = idleLabel;
    refresh();
  });

  window.addEventListener('beforeunload', (event) => {
    if (leaving || !isDirty()) return;
    event.preventDefault();
    event.returnValue = '';
  });

  function ask(action) {
    pending = action;
    dialog.showModal();
  }

  document.addEventListener('click', (event) => {
    const link = event.target.closest('a[href]');
    if (!link || event.defaultPrevented || event.button !== 0) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    if (link.target === '_blank' || link.hasAttribute('download')) return;
    if (link.getAttribute('href').startsWith('#')) return;
    if (leaving || !isDirty()) return;
    event.preventDefault();
    ask(() => { window.location.href = link.href; });
  });

  // Otro formulario de la misma pantalla (ej. subir una foto a la galería) también recarga.
  document.addEventListener('submit', (event) => {
    const other = event.target;
    if (other === form || event.defaultPrevented || leaving || !isDirty()) return;
    event.preventDefault();
    ask(() => other.submit());
  });

  dialog.querySelector('[data-leave-stay]').addEventListener('click', () => dialog.close());
  dialog.querySelector('[data-leave-go]').addEventListener('click', () => {
    leaving = true;
    dialog.close();
    if (pending) pending();
  });
}());

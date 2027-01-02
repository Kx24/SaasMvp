// MOD-01 3b-3: selector de medios (modal con la grilla del pool).
//
// Lee GET /dashboard/media/pool/?page=N (24 por página) y deja el id elegido en un
// <input type="hidden"> del formulario existente; se guarda con "Guardar" de siempre.
// Sin plugins de Alpine: el foco se atrapa a mano. Se carga sin defer en <head> para
// registrar alpine:init antes de que Alpine arranque.
document.addEventListener('alpine:init', () => {
  const FOCUSABLE = 'button:not([disabled]), a[href], input:not([disabled]), [tabindex]:not([tabindex="-1"])';

  Alpine.data('mediaPicker', () => ({
    open: false,
    loading: false,
    error: false,
    loaded: false,
    items: [],
    page: 0,
    hasNext: false,
    selectedId: null,
    chosen: null, // {id, thumbnail_url, alt}
    poolUrl: '',
    fileInput: null,
    trigger: null,

    init() {
      this.poolUrl = this.$el.dataset.poolUrl;
      const fileId = this.$el.dataset.fileInput;
      this.fileInput = fileId ? document.getElementById(fileId) : null;
      if (this.fileInput) {
        // Subir por el input de archivo gana sobre lo elegido: se descarta la elección.
        this.fileInput.addEventListener('change', () => {
          if (this.fileInput.files && this.fileInput.files.length) this.discard();
        });
      }
    },

    get selected() {
      return this.items.find((item) => item.id === this.selectedId) || null;
    },
    get empty() {
      return this.loaded && !this.error && !this.loading && this.items.length === 0;
    },

    async show() {
      this.trigger = document.activeElement;
      this.open = true;
      document.body.classList.add('overflow-hidden');
      this.selectedId = this.chosen ? this.chosen.id : null;
      // El foco entra antes de cargar: si no, Escape y Tab no responden mientras tanto.
      this.focusFirst();
      if (!this.loaded) await this.load(1);
    },

    close() {
      this.open = false;
      document.body.classList.remove('overflow-hidden');
      if (this.trigger && this.trigger.focus) this.trigger.focus();
    },

    async load(page) {
      this.loading = true;
      this.error = false;
      try {
        const response = await fetch(`${this.poolUrl}?page=${page}`, {
          headers: { Accept: 'application/json' },
          credentials: 'same-origin',
        });
        if (!response.ok) throw new Error(String(response.status));
        const data = await response.json();
        this.items = page === 1 ? data.results : this.items.concat(data.results);
        this.page = data.page;
        this.hasNext = data.has_next;
        this.loaded = true;
      } catch (err) {
        this.error = true;
      } finally {
        this.loading = false;
      }
    },

    retry() {
      this.load(this.loaded ? this.page + 1 : 1);
    },

    loadMore() {
      this.load(this.page + 1);
    },

    pick(item) {
      this.selectedId = item.id;
    },

    confirm() {
      const item = this.selected;
      if (!item) return;
      this.chosen = { id: item.id, thumbnail_url: item.thumbnail_url, alt: item.alt_text || item.title || '' };
      this.setInput(String(item.id));
      if (this.fileInput) this.fileInput.value = '';
      this.close();
    },

    discard() {
      this.chosen = null;
      this.setInput('');
    },

    // Cambiar .value por código no avisa: save_form.js necesita el evento (DASH-12b).
    setInput(value) {
      this.$refs.input.value = value;
      this.$refs.input.dispatchEvent(new Event('change', { bubbles: true }));
    },

    focusFirst() {
      this.$nextTick(() => {
        const first = this.$refs.dialog.querySelector(FOCUSABLE);
        if (first) first.focus();
      });
    },

    // Tab queda dentro del modal; Escape lo cierra (lo llama keydown del diálogo).
    trap(event) {
      if (event.key === 'Escape') {
        event.preventDefault();
        this.close();
        return;
      }
      if (event.key !== 'Tab') return;
      const nodes = Array.from(this.$refs.dialog.querySelectorAll(FOCUSABLE))
        .filter((node) => node.offsetParent !== null);
      if (!nodes.length) return;
      const first = nodes[0];
      const last = nodes[nodes.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    },
  }));
});

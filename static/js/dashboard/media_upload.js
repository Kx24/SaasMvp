// MOD-01 parte 2b: uploader de la pantalla Medios (subida múltiple con progreso y video por URL).
//
// Flujo por foto (endpoints JSON de la parte 1):
//   1. POST firma-lote (hasta 20 firmas por request; así una tanda de más de 30 fotos no agota
//      el límite de firmas). Las firmas se consumen en orden; el reintento pide una individual
//      (POST firma). 403 = sin cupo, 429 = demasiados intentos.
//   2. XHR a Cloudinary (único paso con progreso; fetch no expone el de subida)
//   3. POST confirmar -> crea el MediaAsset (201 nuevo, 200 ya existía, 403 sin cupo)
// El servidor es la autoridad del cupo; el navegador solo evita pedir firmas que sabe inútiles.
// Se carga sin defer en <head> para registrar alpine:init antes de que Alpine arranque.
document.addEventListener('alpine:init', () => {
  const CONCURRENCY = 3;
  const BATCH_MAX = 20;
  const SIGNATURE_TTL = 50 * 60; // segundos; Cloudinary acepta firmas de hasta 1 h
  const MSG_NETWORK = 'Se cortó la conexión';
  const MSG_NO_QUOTA = 'Sin cupo en tu plan';
  const MSG_FORBIDDEN = 'No pudimos validar tu sesión. Recarga la página.';
  // El cupo responde 403 con {error}; CSRF y permisos responden 403 en HTML.
  const forbidden = (res) => (res.data.error ? { quota: true } : { message: MSG_FORBIDDEN });
  const MSG_GENERIC = 'No pudimos subir esta foto.';

  Alpine.data('mediaUploader', () => ({
    tab: 'photos',
    dragging: false,
    queue: [],
    summary: '',
    live: '',
    remaining: null, // null = sin tope
    used: 0,
    limit: null,
    maxMb: 10,
    formats: [],
    urls: {},
    signatures: [],
    signaturePromise: null,
    nextId: 1,
    video: { url: '', busy: false, error: '', notice: '' },

    init() {
      const d = this.$el.dataset;
      this.urls = { sign: d.signUrl, signBatch: d.signBatchUrl, confirm: d.confirmUrl, embed: d.embedUrl };
      this.remaining = d.remaining === '' ? null : parseInt(d.remaining, 10);
      this.used = parseInt(d.used, 10) || 0;
      this.limit = d.limit === '' ? null : parseInt(d.limit, 10);
      this.maxMb = parseInt(d.maxMb, 10) || 10;
      this.formats = (d.formats || '').split(',').filter(Boolean);
      window.addEventListener('beforeunload', (event) => {
        if (this.queue.some((item) => item.status === 'uploading' || item.status === 'waiting')) {
          event.preventDefault();
          event.returnValue = '';
        }
      });
    },

    // ---------- Estado derivado ----------
    get atLimit() {
      return this.remaining !== null && this.remaining <= 0;
    },
    get quotaText() {
      return this.remaining === null ? '' : `Te quedan ${this.remaining}`;
    },
    get busy() {
      return this.queue.some((item) => item.status === 'uploading' || item.status === 'waiting');
    },

    sizeText(bytes) {
      if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
      return `${Math.max(1, Math.round(bytes / 1024))} KB`;
    },
    statusText(item) {
      switch (item.status) {
        case 'waiting': return 'En espera';
        case 'uploading': return `Subiendo ${item.progress} %`;
        case 'done': return 'Lista';
        case 'nocap': return MSG_NO_QUOTA;
        default: return item.error;
      }
    },

    // ---------- Pestañas ----------
    setTab(tab) {
      this.tab = tab;
    },
    onTabKey(event) {
      const order = ['photos', 'video'];
      let index = order.indexOf(this.tab);
      if (event.key === 'ArrowRight') index = (index + 1) % order.length;
      else if (event.key === 'ArrowLeft') index = (index + order.length - 1) % order.length;
      else if (event.key === 'Home') index = 0;
      else if (event.key === 'End') index = order.length - 1;
      else return;
      event.preventDefault();
      this.tab = order[index];
      this.$nextTick(() => document.getElementById(`media-tab-${this.tab}`).focus());
    },

    // ---------- Selección de archivos ----------
    onPick(event) {
      const files = Array.from(event.target.files || []);
      event.target.value = '';
      this.addFiles(files);
    },
    onDrop(event) {
      this.dragging = false;
      this.addFiles(Array.from((event.dataTransfer && event.dataTransfer.files) || []));
    },

    reservedCount() {
      return this.queue.filter((i) => i.status === 'waiting' || i.status === 'uploading').length;
    },
    previewFor(file, ext) {
      // Chrome no pinta HEIC: queda el ícono genérico hasta que confirmar devuelva thumbnail_url.
      const isHeic = ext === 'heic' || ext === 'heif' || /heic|heif/.test(file.type);
      return !isHeic && file.type.startsWith('image/') ? URL.createObjectURL(file) : null;
    },
    revoke(item) {
      if (item.previewUrl && item.previewUrl.startsWith('blob:')) URL.revokeObjectURL(item.previewUrl);
      item.previewUrl = null;
    },

    addFiles(files) {
      if (!files.length) return;
      if (!this.busy) {
        // Tanda nueva: se descarta la cola anterior (y sus vistas previas).
        this.queue.forEach((item) => this.revoke(item));
        this.queue = [];
      }
      this.summary = '';
      let free = this.remaining === null ? Infinity : this.remaining - this.reservedCount();
      files.forEach((file) => {
        const ext = (file.name.split('.').pop() || '').toLowerCase();
        const item = {
          id: this.nextId++, file, name: file.name, size: file.size,
          status: 'waiting', progress: 0, error: '', retry: false,
          previewUrl: this.previewFor(file, ext),
        };
        if (file.size > this.maxMb * 1024 * 1024) {
          item.status = 'error';
          item.error = `Supera ${this.maxMb} MB`;
        } else if (!this.formats.includes(ext)) {
          item.status = 'error';
          item.error = 'Formato no permitido';
        } else if (free <= 0) {
          item.status = 'nocap';
        } else {
          free -= 1;
        }
        this.queue.push(item);
        const stored = this.queue[this.queue.length - 1];
        if (stored.status === 'error' || stored.status === 'nocap') this.revoke(stored);
      });
      this.announce();
      this.pump();
      this.finishIfIdle();
    },

    retry(item) {
      const others = this.queue.filter(
        (i) => i !== item && (i.status === 'waiting' || i.status === 'uploading')).length;
      if (this.remaining !== null && this.remaining - others <= 0) {
        item.status = 'nocap';
        item.error = '';
        this.revoke(item);
        this.finishIfIdle();
        return;
      }
      item.status = 'waiting';
      item.error = '';
      item.progress = 0;
      item.retry = false;
      item.single = true; // el reintento pide una firma individual
      this.summary = '';
      this.pump();
    },

    // ---------- Cola ----------
    pump() {
      let active = this.queue.filter((i) => i.status === 'uploading').length;
      for (const item of this.queue) {
        if (active >= CONCURRENCY) break;
        if (item.status === 'waiting') {
          item.status = 'uploading';
          item.progress = 0;
          item.hasSignature = false;
          active += 1;
          this.upload(item);
        }
      }
    },

    async upload(item) {
      try {
        const signed = await this.signatureFor(item);
        const cloud = await this.sendToCloudinary(item, signed);
        const confirmed = await this.post(this.urls.confirm, { public_id: cloud.public_id });
        if (confirmed.status === 403) throw forbidden(confirmed);
        if (!confirmed.ok) throw { message: confirmed.data.error || MSG_GENERIC };
        this.onUploaded(item, confirmed);
      } catch (err) {
        this.onFailed(item, err);
      }
      this.announce();
      this.pump();
      this.finishIfIdle();
    },

    onUploaded(item, response) {
      item.status = 'done';
      item.progress = 100;
      this.revoke(item);
      if (response.status === 201) {
        this.insertTile(response.data, false);
        this.used += 1;
        if (this.remaining !== null) this.remaining = Math.max(this.remaining - 1, 0);
        this.updateCounter();
      }
      item.previewUrl = response.data.thumbnail_url || null;
    },

    onFailed(item, err) {
      this.revoke(item);
      if (err && err.quota) {
        // El servidor manda: esta y las que siguen en espera quedan sin cupo.
        item.status = 'nocap';
        this.queue.filter((i) => i.status === 'waiting').forEach((i) => {
          i.status = 'nocap';
          this.revoke(i);
        });
        this.remaining = 0;
        this.signatures = [];
        return;
      }
      item.status = 'error';
      item.retry = true;
      item.error = (err && err.message) || MSG_NETWORK;
    },

    announce() {
      const total = this.queue.filter((i) => ['waiting', 'uploading', 'done'].includes(i.status)).length;
      const done = this.queue.filter((i) => i.status === 'done').length;
      if (total) this.live = `${done} de ${total} subidas`;
    },

    finishIfIdle() {
      if (this.busy || !this.queue.length) return;
      const count = (status) => this.queue.filter((i) => i.status === status).length;
      const done = count('done');
      const nocap = count('nocap');
      const failed = count('error');
      const parts = [];
      if (nocap || failed) {
        if (done) parts.push(`${done} ${done === 1 ? 'subida' : 'subidas'}`);
        if (nocap) parts.push(`${nocap} sin cupo`);
        if (failed) parts.push(`${failed} con error`);
      } else if (done) {
        parts.push(`${done} ${done === 1 ? 'foto subida' : 'fotos subidas'}`);
      }
      this.summary = parts.join(', ');
      if (this.summary) this.live = this.summary;
    },

    // ---------- Firmas ----------
    async signatureFor(item) {
      if (item.single) {
        item.single = false;
        const single = await this.post(this.urls.sign, {});
        if (single.status === 403) throw forbidden(single);
        if (!single.ok) throw { message: single.data.error || MSG_GENERIC };
        item.hasSignature = true;
        return single.data;
      }
      for (;;) {
        const cutoff = Date.now() / 1000 - SIGNATURE_TTL;
        this.signatures = this.signatures.filter((sig) => sig.timestamp > cutoff);
        if (this.signatures.length) {
          item.hasSignature = true;
          return this.signatures.shift();
        }
        // Un solo pedido en vuelo: los demás archivos esperan el mismo lote.
        if (!this.signaturePromise) {
          this.signaturePromise = this.fetchSignatures().finally(() => { this.signaturePromise = null; });
        }
        await this.signaturePromise;
      }
    },

    async fetchSignatures() {
      // Solo los que aún no tienen firma: los que ya subiendo con la suya no cuentan.
      const pending = this.queue.filter(
        (i) => i.status === 'waiting' || (i.status === 'uploading' && !i.hasSignature)).length;
      const count = Math.min(BATCH_MAX, Math.max(pending, 1));
      const res = await this.post(this.urls.signBatch, { count });
      if (res.status === 403) throw forbidden(res);
      if (!res.ok) throw { message: res.data.error || MSG_GENERIC };
      const list = res.data.signatures || [];
      if (!list.length) throw { quota: true };
      this.signatures.push(...list);
    },

    // ---------- Red ----------
    csrfToken() {
      const input = this.$root.querySelector('input[name="csrfmiddlewaretoken"]');
      return input ? input.value : '';
    },

    async post(url, params) {
      let response;
      try {
        response = await fetch(url, {
          method: 'POST',
          credentials: 'same-origin',
          headers: { 'X-CSRFToken': this.csrfToken() },
          body: new URLSearchParams(params),
        });
      } catch (e) {
        throw { message: MSG_NETWORK };
      }
      let data = {};
      try { data = await response.json(); } catch (e) { data = {}; }
      return { ok: response.ok, status: response.status, data };
    },

    sendToCloudinary(item, signed) {
      return new Promise((resolve, reject) => {
        const form = new FormData();
        form.append('file', item.file);
        ['api_key', 'timestamp', 'signature', 'folder', 'public_id', 'allowed_formats']
          .forEach((key) => form.append(key, signed[key]));
        const xhr = new XMLHttpRequest();
        xhr.open('POST', signed.upload_url);
        xhr.upload.onprogress = (event) => {
          if (event.lengthComputable) item.progress = Math.round((event.loaded / event.total) * 100);
        };
        xhr.onerror = () => reject({ message: MSG_NETWORK });
        xhr.onload = () => {
          let body = {};
          try { body = JSON.parse(xhr.responseText); } catch (e) { body = {}; }
          if (xhr.status >= 200 && xhr.status < 300 && body.public_id) {
            resolve(body);
          } else {
            reject({ message: (body.error && body.error.message) || MSG_GENERIC });
          }
        };
        xhr.send(form);
      });
    },

    // ---------- Grilla ----------
    insertTile(data, isEmbed) {
      const template = document.getElementById('media-tile-template');
      const grid = document.getElementById('media-grid');
      if (!template || !grid) return;
      const tile = template.content.cloneNode(true).firstElementChild;
      tile.dataset.assetId = data.id;

      const img = tile.querySelector('[data-thumb]');
      const fallback = tile.querySelector('[data-fallback]');
      if (data.thumbnail_url) {
        img.src = data.thumbnail_url;
        fallback.remove();
      } else {
        img.remove();
        fallback.hidden = false;
        fallback.textContent = /vimeo/.test(data.embed_url || '') ? 'Vimeo' : 'YouTube';
      }
      if (!isEmbed) tile.querySelectorAll('[data-embed]').forEach((el) => el.remove());

      const form = tile.querySelector('[data-delete-form]');
      if (form) {
        form.action = form.getAttribute('action').replace('/0/', `/${data.id}/`);
        tile.querySelector('[data-delete-button]').setAttribute(
          'aria-label', isEmbed ? 'Borrar video' : 'Borrar foto');
      }
      grid.prepend(tile);
      const empty = document.getElementById('media-empty');
      if (empty) empty.remove();
    },

    updateCounter() {
      const badge = document.getElementById('media-counter');
      if (!badge) return;
      badge.textContent = this.limit === null
        ? `${this.used} fotos` : `${this.used} de ${this.limit} fotos`;
    },

    // ---------- Video por URL ----------
    async addVideo() {
      const v = this.video;
      if (v.busy) return;
      v.error = '';
      v.notice = '';
      if (!v.url.trim()) {
        v.error = 'Pega el enlace de un video de YouTube o Vimeo.';
        this.$refs.videoUrl.focus();
        return;
      }
      v.busy = true;
      try {
        const res = await this.post(this.urls.embed, { url: v.url.trim() });
        if (res.ok) {
          if (res.status === 201) this.insertTile(res.data, true);
          v.notice = res.status === 201 ? 'Video agregado' : 'Ese video ya estaba en tus medios';
          v.url = ''; // el aviso ya es role="status": no se duplica en la región live
        } else {
          v.error = res.data.error || 'No pudimos agregar el video.';
        }
      } catch (err) {
        v.error = err.message || MSG_NETWORK;
      } finally {
        v.busy = false;
      }
      if (v.error) this.$refs.videoUrl.focus();
    },
  }));
});

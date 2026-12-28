/**
 * AndesScale — canvas_global.js
 * Malla de nodos reactiva al pulso que emite el logo (#logo-principal).
 * Dibuja el fondo fijo (#globalCanvas) y, si existe, el del hero (#heroCanvas).
 *
 * PERF-04: ocupaba el procesador del celular mientras se escribía el login.
 * - 30 cuadros por segundo; la velocidad depende del tiempo, no de la pantalla.
 * - Las líneas en reposo de una misma dirección salen en un solo trazo.
 * - Se detiene si no se ve, con la pestaña oculta o al escribir en un campo.
 */
(function () {
    const SPACING = 70;
    const MAX_CONNECTION_DIST = 110;
    const PULSE_INTERVAL = 2200;
    const PULSE_WIDTH = 40;
    const FRAME_MS = 1000 / 30;
    const BASE_FRAME_MS = 1000 / 60; // speed está en px por cuadro a 60 fps
    const IDLE = 0.01;
    // Vecinos de cada nodo: derecha, abajo y las dos diagonales. El resto queda
    // siempre a más de MAX_CONNECTION_DIST.
    const DIRECTIONS = [[1, 0], [0, 1], [1, 1], [1, -1]];

    const FIELDS = 'input, textarea, select';
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

    function createMesh(canvas, speed, push) {
        const ctx = canvas.getContext('2d');
        let nodes = [];
        let links = []; // una lista de pares por dirección
        let pulses = [];
        let sincePulse = 0;

        function resize() {
            const width = canvas.offsetWidth;
            const height = canvas.offsetHeight;
            if (canvas.width === width && canvas.height === height && nodes.length) return;
            canvas.width = width;
            canvas.height = height;
            const cols = Math.ceil(width / SPACING) + 1;
            const rows = Math.ceil(height / SPACING) + 1;
            nodes = [];
            for (let c = 0; c < cols; c++) {
                for (let r = 0; r < rows; r++) {
                    const x = c * SPACING;
                    const y = r * SPACING;
                    nodes.push({ baseX: x, baseY: y, x: x, y: y, active: 0 });
                }
            }
            links = DIRECTIONS.map(([dc, dr]) => {
                const pairs = [];
                for (let c = 0; c + dc < cols; c++) {
                    for (let r = 0; r < rows; r++) {
                        if (r + dr < 0 || r + dr >= rows) continue;
                        pairs.push([nodes[c * rows + r], nodes[(c + dc) * rows + r + dr]]);
                    }
                }
                return pairs;
            });
            draw();
        }

        function spawnPulse() {
            const logo = document.getElementById('logo-principal');
            const rect = logo && logo.getBoundingClientRect();
            pulses.push({
                x: rect ? rect.left + rect.width / 2 : canvas.width / 2,
                y: rect ? rect.top + rect.height / 2 : canvas.height / 2,
                radius: 0,
            });
        }

        function step(ms) {
            const frames = ms / BASE_FRAME_MS;
            const maxRadius = Math.max(canvas.width, canvas.height);
            sincePulse += ms;
            if (sincePulse >= PULSE_INTERVAL) {
                sincePulse = 0;
                spawnPulse();
            }
            for (const p of pulses) p.radius += speed * frames;
            pulses = pulses.filter((p) => p.radius < maxRadius);

            const decay = Math.pow(0.92, frames);
            for (const node of nodes) {
                node.x = node.baseX;
                node.y = node.baseY;
                node.active *= decay;
                for (const p of pulses) {
                    const dx = node.baseX - p.x;
                    const dy = node.baseY - p.y;
                    const dist = Math.sqrt(dx * dx + dy * dy);
                    const diff = Math.abs(dist - p.radius);
                    if (diff >= PULSE_WIDTH) continue;
                    const force = 1 - diff / PULSE_WIDTH;
                    if (dist !== 0) {
                        node.x += (dx / dist) * force * push;
                        node.y += (dy / dist) * force * push;
                    }
                    node.active = Math.max(node.active, force);
                }
            }
        }

        function strokeLines(pairs, alpha) {
            ctx.strokeStyle = `rgba(29, 78, 216, ${alpha})`;
            ctx.beginPath();
            for (const [a, b] of pairs) {
                ctx.moveTo(a.x, a.y);
                ctx.lineTo(b.x, b.y);
            }
            ctx.stroke();
        }

        function draw() {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            ctx.lineWidth = 1;
            for (const pairs of links) {
                const idle = [];
                for (const pair of pairs) {
                    const [a, b] = pair;
                    const active = a.active + b.active;
                    if (Math.hypot(a.x - b.x, a.y - b.y) >= MAX_CONNECTION_DIST) continue;
                    if (active < IDLE) idle.push(pair);
                    else strokeLines([pair], 0.08 + active * 0.35);
                }
                strokeLines(idle, 0.08);
            }
        }

        return { canvas, resize, step, draw, visible: true };
    }

    function start() {
        const meshes = [];
        [['globalCanvas', 1.5, 8], ['heroCanvas', 2.5, 12]].forEach(([id, speed, push]) => {
            const canvas = document.getElementById(id);
            if (canvas) meshes.push(createMesh(canvas, speed, push));
        });
        if (!meshes.length) return;

        let request = null;
        let last = 0;

        const typing = () => !!document.activeElement && document.activeElement.matches(FIELDS);

        function frame(now) {
            request = requestAnimationFrame(frame);
            const elapsed = now - last;
            // -1: tolera que el cuadro llegue apenas antes de tiempo.
            if (elapsed < FRAME_MS - 1) return;
            last = now;
            for (const mesh of meshes) {
                if (!mesh.visible) continue;
                mesh.step(Math.min(elapsed, 100)); // sin saltos al volver de una pausa
                mesh.draw();
            }
        }

        function update() {
            const run = !document.hidden && !reducedMotion.matches && !typing()
                && meshes.some((mesh) => mesh.visible);
            if (run && request === null) {
                request = requestAnimationFrame(frame);
            } else if (!run && request !== null) {
                cancelAnimationFrame(request);
                request = null;
            }
        }

        const observer = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                meshes.find((mesh) => mesh.canvas === entry.target).visible = entry.isIntersecting;
            });
            update();
        });
        meshes.forEach((mesh) => { mesh.resize(); observer.observe(mesh.canvas); });

        window.addEventListener('resize', () => meshes.forEach((mesh) => mesh.resize()));
        document.addEventListener('visibilitychange', update);
        document.addEventListener('focusin', update);
        // Al pasar de un campo a otro el foco queda un instante en la página.
        document.addEventListener('focusout', () => setTimeout(update, 0));
        reducedMotion.addEventListener('change', update);
        update();
    }

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
    else start();
})();

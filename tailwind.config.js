/**
 * Config compartida por TODOS los temas (sistema de diseño, #AUD-11/#TOOL-04).
 *
 * Los colores NO son hex fijos -- apuntan a las variables CSS que cada
 * base.html define en su propio bloque `:root`, templadas desde
 * ClientSettings. Un solo compilado (static/css/output.css) sirve a los
 * 3 tenants reales; el color real lo resuelve el navegador según qué
 * :root cargó esa página. Antes cada tema repetía su propio
 * tailwind.config con hex hardcodeado Y su propio bloque :root con el
 * mismo valor otra vez, sin relación entre ambos -- dos fuentes de
 * verdad para el mismo dato (ver informe "Tailwind, hoy").
 *
 * `body`/`sans` conviven como alias del mismo token: `andesscale` ya
 * usaba `font-body` en vez de `font-sans` antes de esta migración: se
 * deja el alias para no forzar un rename de clases en sus templates,
 * pero `sans` es el nombre preferido para temas nuevos (ver
 * docs/design-system.md).
 *
 * Nota: la paleta fija de Rancho Cachimba (dorado/claro/tierra/carbon,
 * definida en su :root) no se agrega acá -- se confirmó que ningún
 * template la usa como clase Tailwind (`bg-dorado`, etc.), solo como
 * `var(--amarillo-dorado)` en estilos inline. Config de Tailwind muerta,
 * no se migra.
 */
/*
 * Canal alfa (#CONS-14, 2026-11-28): con el color como `var(--x)` a
 * secas, Tailwind 3 no puede aplicar modificadores de opacidad y descarta
 * EN SILENCIO cada `bg-primary/60`, `ring-primary/20`, `from-primary/10`...
 * (~60 usos en templates/; p.ej. 4 de las 6 barras del gráfico del hero de
 * andesscale salían sin fondo). `<alpha-value>` lo reemplaza Tailwind por
 * la opacidad (o 1 sin modificador); color-mix() la aplica sobre la
 * variable sin exigir que ClientSettings guarde el color en canales RGB.
 */
const brand = (cssVar) =>
  `color-mix(in srgb, var(${cssVar}) calc(<alpha-value> * 100%), transparent)`;

/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./templates/**/*.html', './apps/**/templates/**/*.html', './static/js/**/*.js'],
  theme: {
    extend: {
      colors: {
        primary: brand('--color-primary'),
        secondary: brand('--color-secondary'),
        accent: brand('--color-accent'),
      },
      fontFamily: {
        sans: ['var(--font-sans)', 'system-ui', 'sans-serif'],
        body: ['var(--font-sans)', 'system-ui', 'sans-serif'],
        display: ['var(--font-display)', 'system-ui', 'sans-serif'],
      },
      // Entrada del menú móvil (navbar_stripe, UX-01).
      keyframes: {
        'menu-fade': { from: { opacity: '0' } },
        'menu-drop': { from: { transform: 'translateY(-0.5rem)' } },
      },
      animation: {
        'menu-fade': 'menu-fade 0.15s ease-out',
        'menu-drop': 'menu-drop 0.2s ease-out',
      },
    },
  },
  plugins: [],
};

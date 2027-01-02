# Sistema de diseño: contrato de tema y componentes compartidos

Paso 2 de `#AUD-11` (consolida `#AUD-11` + `#TOOL-04` + `#DS-01`/`#DS-02` — ver
`Documentacion/KANBAN_PROYECTO.md`). Este documento no migra nada: deja por
escrito el contrato que ya cumple el pipeline de build (Paso 1) y la regla de
componentes compartidos, para que la próxima vez que haga falta un tema nuevo
o un componente repetido, el camino correcto sea obvio.

## 1. Contrato de variables CSS (obligatorio en todo `base.html`)

Árbol de temas (COMP-02): `templates/themes/{default,servelec,andesscale}` +
`templates/components/` (compartidos) + `ranchocachimba` solo en su rama.
`themes/electricidad` se archivó (historial de git).

Cada tema (`themes/servelec`, `themes/andesscale`, `ranchocachimba`,
`themes/default`) define, en un único bloque `:root` dentro de su
`base.html`, templado desde `ClientSettings`:

```css
:root {
    --color-primary:   {{ client.settings.primary_color|default:"#..." }};
    --color-secondary: {{ client.settings.secondary_color|default:"#..." }};
    --color-accent:    {{ client.settings.accent_color|default:"#..." }};
    --font-sans:       '{{ client.settings.font_family|default:"Inter" }}';
    --font-display:    '...';
}
```

`tailwind.config.js` (raíz del repo, compartido por todos los temas) referencia
estas variables directo — `colors.primary` es `var(--color-primary)`, no un
hex — así que un tenant nuevo con una paleta distinta no requiere tocar el
config ni recompilar nada especial, solo cambiar los valores en
`ClientSettings`.

Reglas duras (rompieron algo real, no son estilo):

- **Un solo bloque `:root` por página.** Antes de `#AUD-11` cada tema tenía la
  paleta duplicada dos veces — una en un `tailwind.config` JS inline, otra en
  un `:root` CSS aparte — y las dos copias no se referenciaban entre sí.
- **Nombres de fuente con comillas** dentro de `--font-sans`/`--font-display`
  (`'{{ ... }}'`, no `{{ ... }}` a secas) — un nombre con espacio rompe
  `font-family: var(--font-sans)` sin comillas.
- **Ningún comentario Django `{# ... #}` puede cruzar un salto de línea.**
  `django.template.base.tag_re` se compila sin `re.DOTALL`: un comentario
  multilínea no matchea como tag y Django lo dejaba como texto literal,
  visible en la página (`#BUG-01`, ver kanban). Partir en un `{# ... #}` por
  línea.
- **Sin `cdn.tailwindcss.com` ni `tailwind.config` inline.** El único link de
  CSS es `<link rel="stylesheet" href="{% static 'css/output.css' %}">`,
  compilado por `npm run build:css` (ver `tailwind.config.js` y `build.sh`).
- **Alpine.js con versión fijada** (`@3.16.2`), no `@3.x.x` flotante.
- **Sin colores hex ni `style=""` nuevos en `templates/components/`** (`#COMP-06`):
  `apps/core/tests/test_component_tokens.py` congela lo que existe en
  `COMPONENT_STYLE_BASELINE.json` (mismo directorio) y falla si un archivo
  sube su conteo o si uno nuevo trae alguno. Si un cambio lo baja, se ajusta
  el JSON en el mismo commit: solo puede bajar. `:style` de Alpine no cuenta.

Un tema nuevo que no siga este contrato simplemente no va a heredar paleta ni
tipografía del tenant — el resto del sitio (componentes compartidos,
`components/navbar.html`, etc.) asume que estas variables existen.

### Personalización expuesta al tenant (`#AUD-11` Paso 3)

`accent_color` y `font_family` se exponen en `BrandingForm` (dashboard del
tenant). `font_family` es una lista curada (`apps/tenants/fonts.py::FONT_CHOICES`
— Inter, Outfit, Fraunces, Space Grotesk), no texto libre: un valor arbitrario
no tiene Google Font asociada y rompe el fallback en silencio, el mismo tipo
de bug que `#BUG-01`.

El valor elegido controla **`--font-sans` únicamente** (cuerpo de texto).
`--font-display` (títulos) sigue fijo por tema — es una decisión de
identidad visual, no un ajuste de personalización acotada. El `<link>` de
Google Fonts de cada tema se arma con `{% google_fonts_query
client.settings.font_family %}` (tag en `website_tags`, mapea el nombre
curado a su fragmento `family=...:wght@...`) más el font de display fijo del
tema — un solo punto por `base.html`, el mismo que tocó el Paso 1.

**Excepción:** `andesscale` no aplica `font_family` (ni `secondary_color`/
`accent_color`, precedente ya establecido en Paso 1) — es la marca propia,
un solo tenant real, sin necesidad de personalización. Mismo criterio que
la sección 2b de abajo: la excepción está comentada explícitamente en el
archivo, no es un olvido.

## 2. Regla de componentes compartidos (`#RC-09`)

Antes de escribir un componente que podría repetirse en más de un tema:
revisar si ya existe una versión equivalente en 2+ temas. Si existe,
generalizarlo a `templates/components/` en vez de duplicarlo.

Dos mecanismos ya en uso — elegir según el caso, no inventar un tercero:

### a) Parámetro de modo + slots de override (el caso normal)

Precedente real: `templates/components/media_collection.html`. Un solo
componente compartido, con:

- **Un parámetro de modo** (`mode="slideshow"|"grid"`) que decide la
  estructura — no dos componentes casi idénticos por variante.
- **Slots de override opcionales, pasados como ruta de template**
  (`effects`, `overlay`, `theme_ctas`), no como bloques de contenido inline.
  Cada tema pasa su propio archivo (p. ej.
  `components/slots/hero_overlay_theme_servelec.html`) o los deja vacíos para el
  comportamiento por defecto.

Consumido por `themes/servelec/components/hero.html`, `themes/andesscale/components/hero.html`
y `themes/default/components/hero.html` — cada uno un wrapper de ~10 líneas
que llama a `media_collection.html` con sus propios paths de override. Ese
wrapper por tema es aceptable: lo que no debe duplicarse es la lógica de
slideshow/grid en sí.

*(Nota: versiones anteriores de este documento y del kanban citaban "`hero`
con variante `layout: single|split`" como precedente — no existe tal
parámetro en el código; era una descripción inexacta del mecanismo real de
arriba. Corregido acá y en `CLAUDE.md`/kanban al escribir este Paso 2, tal
como pide su propio criterio de verificación.)*

### b) Excepción documentada, no generalizada (cuando el layout es distinto, no solo el estilo)

Precedente real: `ranchocachimba/components/hero.html` — hero de dos fotos
simultáneas lado a lado ("hero split"), estructuralmente distinto del
slideshow de `media_collection.html`. Deliberadamente **no** se forzó a
encajar en el componente compartido; el archivo lo dice explícito en su
propio comentario ("Específico de este theme — Servelec sigue con el
slideshow genérico... sin tocarse").

Regla: si la diferencia es de *estilo* (colores, tipografía, efectos) →
slot de override sobre el componente compartido (caso a). Si la diferencia
es de *estructura* (otra grilla, otro número de elementos, otra lógica) →
componente propio del tema, documentado igual de explícito que en este caso.
No hay una tercera opción de "generalizar con un flag más" — eso es lo que
ya pasó una vez con el `tailwind.config` duplicado y es el tipo de deuda que
`#AUD-11` vino a sacar, no a repetir en otro lugar.

### Componente `cta` (`components/cta.html`, COMP-01)

Parámetros: `variant` = `"orbs"` (por defecto; fondo oscuro con orbs animados,
dos botones — andesscale) | `"glow"` (fondo verde con brillo, badge y botón +
teléfono de `client.settings.contact_phone` — servelec); `client`.
Slots: ninguno por ahora (las dos variantes difieren en estructura de fondo y
botones; se resuelven por `variant`). `themes/default` no usa `cta`.
El `home.html` del tema incluye el compartido directamente
(`{% include 'components/cta.html' with variant='glow' %}`); **no** crear
`themes/<tema>/components/cta.html`: el loader lo resolvería primero y el
include se llamaría a sí mismo. Equivalencia de HTML:
`apps/core/tests/test_component_cta.py` + `apps/core/tests/fixtures/cta_*.html`.

### Componente `about` (`components/about.html`, COMP-01)

Parámetros: `variant` = `"stripe"` (por defecto; cuadrícula tenue, tres métricas y
tres cards de valor si no hay imagen — andesscale) | `"blocks"` (bloques de color
en las esquinas, botón "Contáctanos" a `#contacto` — servelec). Los datos salen de
`{% get_section 'about' %}` (título, subtítulo, descripción, imagen); `client` para
el texto de reemplazo de `blocks`.
Slots: ninguno por ahora (las variantes difieren en estructura). `themes/default`
no tiene componente `about`: su `home.html` renderiza la sección en línea.
El `home.html` del tema incluye el compartido directamente
(`{% include 'components/about.html' with variant='blocks' %}`); **no** crear
`themes/<tema>/components/about.html` (el loader lo resolvería primero y el include
se llamaría a sí mismo). Equivalencia de HTML:
`apps/core/tests/test_component_about.py` + `apps/core/tests/fixtures/about_*.html`.

### Componente `services` (`components/services.html`, COMP-01)

Parámetros: `variant` = `"stripe"` (por defecto; grilla fija de 3 columnas, badge
`text-primary` — andesscale) | `"adaptive"` (4 servicios → 4 columnas, 5 → última fila
centrada, badge `text-primary-a11y` — servelec); `subtitle` = texto bajo el título (por
defecto el de andesscale). Contexto: `services` (lista de `Service`, la entrega la vista);
incluye el panel de detalle Alpine (`serviciosSection`). Slots: ninguno por ahora.
`themes/default` no usa componente (su `home.html` renderiza en línea; su
`services.html` huérfano se borró). El `home.html` del tema incluye el compartido
directamente (`{% include "components/services.html" with variant="adaptive" %}`);
**no** crear `themes/<tema>/components/services.html` (el loader lo resolvería primero y
el include se llamaría a sí mismo). Equivalencia de HTML:
`apps/core/tests/test_component_services.py` + `apps/core/tests/fixtures/services_*.html`.

### Componente `contact` (`components/contact.html`, COMP-01)

Parámetros: `variant` = `"stripe"` (por defecto; andesscale: datos email/teléfono/WhatsApp,
descripción de la sección y formulario multistep `components/contact_multistep.html`) |
`"servelec"` (datos email/teléfono/dirección en filas enlazables y formulario
`partials/contact_form.html` en panel gris). Contexto: `client.settings` y la sección
`contact` (`get_section`). Slots: ninguno por ahora. El consentimiento (`LEY-01`) y el botón
(`COMP-03`) viven en los formularios, no en el componente. `themes/default` no usa componente
(su `home.html` renderiza en línea). El `home.html` del tema incluye el compartido
directamente (`{% include "components/contact.html" with variant="servelec" %}`); **no**
crear `themes/<tema>/components/contact.html` (el loader lo resolvería primero y el include
se llamaría a sí mismo). Equivalencia de HTML: `apps/core/tests/test_component_contact.py` +
`apps/core/tests/fixtures/contact_*.html`.

### Componente `footer` (`components/footer.html`, COMP-01)

Parámetro: `variant` = `"default"` (omitido; footer genérico de 3 columnas) | `"stripe"`
(andesscale: 4 columnas, redes, WhatsApp, barra con `/privacidad/`) | `"servelec"` (fondo
verde, descripción/logo_footer, crédito Andesscale). Contexto: `client` y `client.settings`.
El marcado de cada variante vive en el slot `components/slots/footer_<variant>.html`;
`footer.html` solo despacha. Los `base.html` de tema incluyen el compartido directamente
(`{% include "components/footer.html" with variant="stripe" %}`); **no** crear
`themes/<tema>/components/footer.html` (el loader lo resolvería primero; el de
`themes/default` estaba vacío y dejaba sin footer al tema base). Equivalencia de HTML:
`apps/core/tests/test_component_footer.py` + `apps/core/tests/fixtures/footer_*.html`.

### Componente `navbar` (`components/navbar.html`, COMP-01)

Parámetro: `variant` = `"simple"` (omitido; navbar global de los tenants sin tema propio) |
`"default"` (tema base: RRSS, CTA configurable, scroll) | `"stripe"` (andesscale: transparente →
glass al hacer scroll, CTA «Empezar ahora») | `"servelec"` (acento eléctrico, teléfono, CTA
«Cotizar»). Contexto: `client`, `client.settings` y `user`. Incluye menú móvil (probar a 375 px)
y botones de sesión; el CTA configurable sale de `components/navbar_cta.html`. El marcado de
cada variante vive en `components/slots/navbar_<variant>.html`; `navbar.html` solo despacha.
Los `base.html` de tema lo incluyen directo (`{% include "components/navbar.html" with
variant="servelec" %}`); **no** crear `themes/<tema>/components/navbar.html`. Equivalencia de
HTML: `apps/core/tests/test_component_navbar.py` + `apps/core/tests/fixtures/navbar_*.html`.

### Componentes `hero_ctas` y `hero_overlay_theme` (COMP-01)

`components/hero_ctas.html`: par de botones del hero. Parámetros: `primary_text`
(«Contáctanos»), `primary_href` (`#contacto`), `primary_style`, `secondary_text`,
`secondary_href` (`#servicios`), `secondary_style`; defaults = tema base (tokens). El botón
secundario solo se renderiza si recibe `secondary_text`.
`components/hero_overlay_theme.html`: gradiente de legibilidad + línea decorativa. Parámetros:
`shade_style`, `line_style`, `line_opacity` (defaults = tema base).
Slots por variante (solo fijan parámetros): `components/slots/hero_ctas_default.html`,
`hero_ctas_servelec.html`, `hero_overlay_theme_servelec.html`; el hero de cada tema los pasa a
`media_collection` como `theme_ctas` / `overlay`. **No** crear
`themes/<tema>/components/hero_ctas.html` ni `hero_overlay_theme.html` (sombrearían al
compartido). Equivalencia de HTML: `apps/core/tests/test_component_hero_ctas.py` +
`apps/core/tests/fixtures/hero_*.html`.

### Selector de medios (`components/dashboard/media_picker.html`, BOLT-91 / MOD-01 3b-3)

Componente **del dashboard** (no de los temas públicos): botón "Elegir de tus fotos" + modal con la
grilla del pool de imágenes del tenant. Va dentro del `<form>` existente; el id elegido viaja en
un `<input type="hidden">` y se guarda con el "Guardar" de siempre.

```django
{% load static %}
{% block extra_head %}<script src="{% static 'js/dashboard/media_picker.js' %}"></script>{% endblock %}  {# sin defer #}
{% include 'components/dashboard/media_picker.html' with field='image_media_id' uid='image' file_input='image-upload' title='Elegir imagen del servicio' %}
```

| Parámetro | Obligatorio | Qué hace |
|---|---|---|
| `field` | sí | Nombre del input oculto: `image_media_id` o `background_media_id`. La vista lo lee con `picked_pool_image(request, field)` (404 si es de otro tenant, embed, inactiva o no numérico). |
| `uid` | sí | Sufijo para los ids de la instancia (`aria-labelledby`); una pantalla puede tener varias (imagen y fondo). |
| `title` | no | Título del modal. |
| `file_input` | no | Id del `<input type="file">` viejo: subir un archivo descarta la elección y elegir del pool vacía el input. |

- No pinta nada sin la variable de contexto `media_picker` (módulo `media` activo + permiso `edit_content`; la pone `dashboard_menu`).
- **Estados:** cargando (8 tarjetas esqueleto, "Usar esta imagen" deshabilitado), vacío ("Aún no tienes imágenes en Medios" + "Ir a Medios"), error ("No pudimos cargar tus imágenes" + "Reintentar"), elegida (borde y check, `aria-pressed`), "Cargar más" si hay otra página; tras confirmar, la vista previa dice "Se guardará al pulsar Guardar".
- **Responsive:** 375 px = pantalla completa, 3 columnas, botones fijos abajo; ≥ 1024 px = modal centrado `max-w-3xl`, 5 columnas.
- **Teclado:** `role="dialog"`, `aria-modal`, foco atrapado a mano (sin plugin de Alpine, compatible con la CSP), Escape cierra y el foco vuelve al botón.
- **Marca:** solo tokens (`primary`, `primary-a11y`); datos de `GET /dashboard/media/pool/?page=N` (24 por página).

### Menú del dashboard por grupos desde el registro (`DASH-01`)

El menú lateral no se escribe a mano: `dashboard_menu` (`apps/accounts/context_processors.py`) arma `dash_menu` con las `MenuEntry` de `apps/tenants/modules.py`, agrupadas por tarea.

- **Grupos fijos y ordenados** (`MENU_GROUPS`): `inicio`, `publicar`, `mensajes`, `mi_sitio`, `ajustes`. `dash_menu` es una lista de `{key, label, entries, direct}`; un grupo sin entradas visibles para el rol (módulo apagado o sin permiso) no aparece.
- **Agregar una entrada:** declarar `MenuEntry(label, url_name, icon, permission, order, group, active_for=())` en el `menu` de su módulo. Elegir el `group`; el `order` solo ordena dentro del grupo. No tocar `base.html`.
- **Rutas hijas:** las pantallas que cuelgan de una entrada (p. ej. `edit_section_dashboard` bajo Secciones) van en `active_for`; `base.html` marca `aria-current="page"` y `.active` con `url_name in entry.match_names`.
- **Render:** `inicio`, `publicar` y `mensajes` con una sola entrada son un enlace directo con el rótulo del grupo; `mi_sitio` y `ajustes` (y cualquier grupo con varias) son rótulo `<p id="menu-group-…">` + `<ul aria-labelledby>`.
- **Encabezado:** el `{% block page_title %}` es el único `<h1>` de la pantalla, visible también en móvil; el subtítulo solo en escritorio.
- **Móvil:** botón "Abrir menú" (`aria-label`, `aria-expanded`), cajón lateral; Escape o el fondo lo cierran y el foco vuelve al botón (Alpine core, sin plugins).

## 3. Dónde se aplica esto

`#RC-09` (landing de Rancho Cachimba por componente, sección por sección) es
el primer trabajo real que va a ejercitar esta regla — antes de escribir cada
sección nueva (experiencias, el pastor, galería, cómo visitar, colegios),
revisar contra este documento primero.

"""
Qué partes del hero dibuja cada tema (#CONS-17).

La pantalla Portada del dashboard ofrece tres cosas, pero no todos los temas
las usan: andesscale dibuja su gráfico (o la imagen de la Section hero) e
ignora el fondo y el carrusel. Sin esta declaración el cliente subía una
imagen que no aparecía en ningún lado.

- ``background``: ``Section(hero).background_image`` como fondo del hero.
- ``slideshow``: fotos de portada (``GalleryItem`` de la Section hero) en
  carrusel. Además exige el módulo Galería: ``get_hero_images`` no las
  muestra con ``enable_gallery`` apagado.
- ``section_image``: ``Section(hero).image`` junto al título (se edita en
  Secciones → Hero).

``apps/tenants/tests_theme_hero_features.py`` renderiza la home real de cada
tema y exige que dibuje exactamente lo declarado: si cambia un ``hero.html``,
esta tabla tiene que cambiar con él.
"""

THEME_HERO_FEATURES = {
    'themes/default': frozenset({'background', 'slideshow'}),
    'themes/servelec': frozenset({'background', 'slideshow'}),
    'themes/andesscale': frozenset({'section_image'}),
}
_FALLBACK = THEME_HERO_FEATURES['themes/default']


def hero_features(client):
    """Partes del hero que el tema de ``client`` realmente muestra hoy."""
    features = set(THEME_HERO_FEATURES.get(client.template, _FALLBACK))
    settings = getattr(client, 'settings', None)
    if not (settings and settings.enable_gallery):
        features.discard('slideshow')
    return frozenset(features)

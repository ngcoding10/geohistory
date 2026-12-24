"""The Spanish map page: es/index.html, made from index.html (after tools/build_assets.py has versioned it) with its
texts in Spanish and its paths one folder up. The JS modules and data are the same files as the English page's;
js/i18n.js sees <html lang="es"> and gives the interface its Spanish from js/es.js. Run by build_assets.main().
Each pair below must match index.html exactly; one that no longer does is reported, and its English stays."""
import json
import os
import re

from common import ROOT

SITE = 'https://ngcoding10.github.io/geohistory/'
PAIRS = [
    ('<html lang="en">', '<html lang="es">'),
    ('<title>GeoHistory · a world history map you can scroll through time</title>',
     '<title>GeoHistory · un mapa de la historia del mundo que recorres en el tiempo</title>'),
    ('Pick any year from 3000 BC to today and see who ruled where, the largest empires, and the wars, treaties and revolutions of that year on an interactive map.',
     'Elige cualquier año desde el 3000 a. C. hasta hoy y mira quién gobernaba dónde, los mayores imperios y las guerras, tratados y revoluciones de ese año en un mapa interactivo.'),
    ('GeoHistory · the world in any year', 'GeoHistory · el mundo en cualquier año'),
    ('Type a year and the map changes to show the empires, borders and events of that time.',
     'Escribe un año y el mapa cambia para mostrar los imperios, las fronteras y los eventos de esa época.'),
    ('A historical world map with empires in bold colours and a timeline',
     'Un mapa histórico del mundo con imperios en colores vivos y una línea de tiempo'),
    ('"inLanguage": "en"', '"inLanguage": "es"'),
    ('<link rel="canonical" href="https://ngcoding10.github.io/geohistory/">', '<link rel="canonical" href="https://ngcoding10.github.io/geohistory/es/">'),
    ('<meta property="og:url" content="https://ngcoding10.github.io/geohistory/">', '<meta property="og:url" content="https://ngcoding10.github.io/geohistory/es/">'),
    ('"url": "https://ngcoding10.github.io/geohistory/"', '"url": "https://ngcoding10.github.io/geohistory/es/"'),
    ('"@id": "https://ngcoding10.github.io/geohistory/#app"', '"@id": "https://ngcoding10.github.io/geohistory/es/#app"'),
    ('>Skip to the year panel<', '>Ir al panel del año<'),
    ('aria-label="GeoHistory home"', 'aria-label="Inicio de GeoHistory"'),
    ('>GeoHistory: a world history map<', '>GeoHistory: un mapa de la historia del mundo<'),
    ('>Search places, empires and events<', '>Busca lugares, imperios y eventos<'),
    ('placeholder="Search places, empires, events"', 'placeholder="Busca lugares, imperios, eventos"'),
    ('aria-label="Search results"', 'aria-label="Resultados de la búsqueda"'),
    ('title="Switch between a globe and a flat map">Flat<', 'title="Cambia entre un globo y un mapa plano">Plano<'),
    ('''title="Draw today's country borders over the map as dashed blue lines">Today's borders<''',
     'title="Dibuja sobre el mapa las fronteras actuales de los países en líneas azules discontinuas">Fronteras actuales<'),
    ('href="pages/index.html" title="Maps of famous years, region by region">Eras<',
     'href="pages/index.html" title="Mapas de años famosos, región por región">Épocas<'),
    ('title="Where the maps and events come from, and how accurate they are">Sources<',
     'title="De dónde vienen los mapas y los eventos, y cuán precisos son">Fuentes<'),
    ('<a id="langLink" class="chip lang" href="https://ngcoding10.github.io/Geohistory-es/" hreflang="es" lang="es" title="Versión en español">ES</a>',
     '<a id="langLink" class="chip lang" href="../" hreflang="en" lang="en" title="English version">EN</a>'),
    ('aria-label="Map of the world in the chosen year"', 'aria-label="Mapa del mundo en el año elegido"'),
    ('>Loading the map…<', '>Cargando el mapa…<'),
    ('aria-label="Map key"', 'aria-label="Leyenda del mapa"'),
    ('>Borders as of …<', '>Fronteras a fecha de …<'),
    ('aria-label="Details"', 'aria-label="Detalles"'),
    ('>, show the panel<', '>, mostrar el panel<'),
    ('aria-label="Show more of the panel"', 'aria-label="Mostrar más del panel"'),
    ('>Loading the year…<', '>Cargando el año…<'),
    ('aria-label="Time controls"', 'aria-label="Controles de tiempo"'),
    ('>Go to a year or date<', '>Ir a un año o una fecha<'),
    ('title="Type a year or a date, like 1914, 44 BC or 4 July 1776"', 'title="Escribe un año o una fecha, como 1914, 44 a. C. o 4 de julio de 1776"'),
    ('type="submit">Go<', 'type="submit">Ir<'),
    ('aria-label="Move through time"', 'aria-label="Moverse en el tiempo"'),
    ('aria-label="Previous change" title="Back to the last year in which borders changed (Shift + Left arrow)"',
     'aria-label="Cambio anterior" title="Volver al último año en que cambiaron las fronteras (Mayús + flecha izquierda)"'),
    ('<span class="tl">Previous change</span>', '<span class="tl">Cambio anterior</span>'),
    ('aria-label="Play" title="Play through time (Space)"', 'aria-label="Reproducir" title="Avanzar en el tiempo (Espacio)"'),
    ('aria-label="Next change" title="Forward to the next year in which borders change (Shift + Right arrow)"',
     'aria-label="Cambio siguiente" title="Ir al siguiente año en que cambian las fronteras (Mayús + flecha derecha)"'),
    ('<span class="tl">Next change</span>', '<span class="tl">Cambio siguiente</span>'),
    ('title="How fast the years go by when you press play"', 'title="Qué tan rápido pasan los años al reproducir"'),
    ('>Speed<', '>Velocidad<'),
    ('aria-label="Play speed"', 'aria-label="Velocidad de reproducción"'),
    ('>Slow · 2 years/s<', '>Lenta · 2 años/s<'),
    ('>Normal · 5 years/s<', '>Normal · 5 años/s<'),
    ('>Fast · 20 years/s<', '>Rápida · 20 años/s<'),
    ('>Fastest · 60 years/s<', '>Muy rápida · 60 años/s<'),
    ('aria-label="Timeline: drag to move through history"', 'aria-label="Línea de tiempo: arrastra para moverte por la historia"'),
    ('>Sources and accuracy<', '>Fuentes y precisión<'),
    ('aria-label="Close"', 'aria-label="Cerrar"'),
    ('>GeoHistory needs JavaScript and WebGL to draw the map.<', '>GeoHistory necesita JavaScript y WebGL para dibujar el mapa.<'),
]


def make(text):
    """es/index.html from the versioned index.html, and the pairs that no longer match."""
    missing = []
    for en, es in PAIRS:
        if en in text:
            text = text.replace(en, es)
        else:
            missing.append(en[:60])
    # paths one folder up: scripts, styles, icons, fonts, the manifest; the import map's keys and values too
    text = re.sub(r'\b(src|href)="(?!https?:|#|\.\./|pages/|data:)((?:js|css|vendor|assets|fonts)/[^"]*|manifest\.webmanifest|analytics\.js)"',
                  r'\1="../\2"', text)
    text = re.sub(r'"\./js/', '"../js/', text)
    text = text.replace('href="./" aria-label', 'href="./" aria-label')   # the logo: the Spanish map itself
    return text, missing


def main():
    with open(os.path.join(ROOT, 'index.html'), encoding='utf-8') as f:
        text, missing = make(f.read())
    os.makedirs(os.path.join(ROOT, 'es'), exist_ok=True)
    p = os.path.join(ROOT, 'es', 'index.html')
    old = open(p, encoding='utf-8').read() if os.path.isfile(p) else None
    if text != old:
        with open(p, 'w', encoding='utf-8') as f:
            f.write(text)
    if missing:
        print('es/index.html: no longer in index.html, left in English:', json.dumps(missing, ensure_ascii=False))
    return text != old


if __name__ == '__main__':
    main()

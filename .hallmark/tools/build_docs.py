"""Build the 12MHZ docs pages from the old pages' content, keeping every word.

Usage: python3 -I .hallmark/tools/build_docs.py old-frontend docs
Writes docs/<page>.html for every page in PAGES (index.html is hand-written)
and docs/search.json for the search box.
"""
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

OLD, NEW = Path(sys.argv[1]), Path(sys.argv[2])

# file, label in the sidebar, group. Order is the reading order (prev/next).
PAGES = [
    ("index.html", "Início", "Começar"),
    ("codigo.html", "Código, o básico", "Guias"),
    ("IDE.html", "IDEs e upload", "Guias"),
    ("git_use.html", "Git no terminal", "Guias"),
    ("AI.html", "Uso de IA", "Guias"),
    ("algoritmo.html", "Algoritmo de exploração", "Referência"),
    ("about.html", "Sobre a equipa", "Equipa"),
    ("otzpt.html", "otzpt", "Equipa"),
    ("santo.html", "Santo", "Equipa"),
]
EXTRA = {  # sidebar entries that are not pages built here
    "Referência": [("https://github.com/otzpt/Maze_12MHZ/blob/main/MICROPYTHON_BASICS.md", "Guia completo de MicroPython (GitHub)")],
}
SOON = ["Roadmap", "Progresso"]
DESC = {
    "codigo.html": "Resumo de MicroPython na Raspberry Pi Pico para o robô da equipa 12MHZ.",
    "IDE.html": "Como instalar o MicroPython na Pico e enviar o código para o robô.",
    "git_use.html": "O mínimo de git para a equipa 12MHZ trabalhar no mesmo repositório.",
    "AI.html": "Como a equipa 12MHZ usa IA: website ou editor, e como pedir.",
    "algoritmo.html": "O algoritmo de exploração do labirinto da equipa 12MHZ, em Python, com o código completo.",
    "about.html": "A equipa 12MHZ e a competição RoboCupJunior Rescue Maze.",
    "otzpt.html": "otzpt, programador da equipa 12MHZ.",
    "santo.html": "Santo, modelador 3D da equipa 12MHZ.",
}
FONTS = """		<link rel="preconnect" href="https://api.fontshare.com">
		<link rel="preconnect" href="https://fonts.googleapis.com">
		<link href="https://api.fontshare.com/v2/css?f[]=clash-display@600&display=swap" rel="stylesheet">
		<link href="https://fonts.googleapis.com/css2?family=Onest:wght@400;500&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">"""
SEARCH = """<form class="search" role="search" action="#" hidden>
					<label class="visually-hidden" for="q">Procurar na documentação</label>
					<input id="q" type="search" name="q" placeholder="Procurar" autocomplete="off" spellcheck="false" aria-controls="q-results" aria-expanded="false">
					<kbd aria-hidden="true">/</kbd>
					<ol id="q-results" class="search-results" aria-label="Resultados" hidden></ol>
				</form>"""
FOOT = """
		<footer class="colophon">
			<div class="container">
				<div class="wall" style="--at: 24%" aria-hidden="true"></div>
				<div class="row">
					<p class="mark">12MHZ</p>
					<p>Equipa de RoboCupJunior Rescue Maze. Código em <a href="https://github.com/otzpt/Maze_12MHZ">github.com/otzpt/Maze_12MHZ</a>, sob a licença AGPL-3.0. Referência do MicroPython em <a href="https://docs.micropython.org/en/latest/rp2/quickref.html">docs.micropython.org</a>.</p>
				</div>
			</div>
		</footer>
	</body>
</html>
"""


def slug(t):
    t = unicodedata.normalize("NFKD", re.sub(r"<[^>]+>", "", t)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def plain(s):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))).strip()


def curly(text):
    """Typographic quotes in prose; code, tags and attributes untouched. All-caps project names marked as names."""
    parts = re.split(r"(<pre>.*?</pre>|<code>.*?</code>|<[^>]+>)", text, flags=re.S)
    out = "".join(p if p.startswith("<") else re.sub(r'"([^"]*)"', "“\\1”", p) for p in parts)
    return re.sub(r'<a href="([^"]+)">([A-Z][A-Z0-9_-]{4,})</a>', r'<a class="brand-name" href="\1">\2</a>', out)


def add_ids(body):
    """Give every h2 an id (keeping existing ones) and return (body, [(id, text)])."""
    items, used = [], set()
    # a section's id moves to its heading, so the old #anchors (#sobre, #projetos) keep working
    body = re.sub(r'<section id="([^"]+)">(\s*)<h2>', r'<section>\2<h2 id="\1">', body)

    def fix(m):
        attrs, text = m.group(1), m.group(2)
        idm = re.search(r'id="([^"]+)"', attrs)
        hid = idm.group(1) if idm else slug(text)
        while hid in used:
            hid += "-2"
        used.add(hid)
        items.append((hid, plain(text)))
        return m.group(0) if idm else f'<h2 id="{hid}"{attrs}>{text}</h2>'

    return re.sub(r"<h2([^>]*)>(.*?)</h2>", fix, body, flags=re.S), items


def from_old(f):
    """(h1, lead, body) from an old page; profile pages lose their in-page nav, which the contents column replaces."""
    src = (OLD / f).read_text()
    b = re.search(r"<body>(.*)</body>", src, re.S).group(1)
    b = re.sub(r"\s*<nav class=\"site\".*?</nav>", "", b, flags=re.S)
    if "<main>" in b:
        hdr = re.search(r"<header>(.*?)</header>", b, re.S).group(1)
        h1 = re.search(r"<h1>(.*?)</h1>", hdr, re.S).group(1)
        lead = re.search(r"<p>(.*?)</p>", hdr, re.S).group(1)
        main = re.search(r"<main>(.*?)</main>", b, re.S).group(1)
        back = re.search(r"<footer>(.*?)</footer>", b, re.S).group(1).strip().replace("<p>", '<p class="back">', 1)
        return h1, lead, main.strip() + "\n" + back
    h1 = re.search(r"<h1>(.*?)</h1>", b, re.S)
    rest = b[h1.end():].lstrip()
    lead = re.match(r"<p>(.*?)</p>", rest, re.S)
    if lead:
        rest = rest[lead.end():]
    return h1.group(1), lead.group(1) if lead else "", rest.strip()


def algoritmo():
    code = html.escape((NEW / "exemplos" / "explorar.py").read_text())
    body = f"""<h2>A ideia</h2>
<p>O robô só conhece os quadrados onde já esteve. Em cada passo vai para o quadrado por visitar mais próximo, procurando em largura pelos caminhos que já conhece. Quando não sobra nenhum, volta à partida pelo caminho mais curto.</p>
<p>É o mesmo algoritmo da <a href="index.html">simulação da página inicial</a>.</p>
<h2>Os quatro passos</h2>
<ol>
<li><strong>Sentir</strong>: ler as quatro paredes do quadrado e guardá-las no mapa.</li>
<li><strong>Escolher</strong>: procurar em largura o quadrado por visitar mais próximo.</li>
<li><strong>Andar</strong>: seguir a rota. Num quadrado preto, recuar e marcá-lo como buraco.</li>
<li><strong>Voltar</strong>: sem nada por visitar, regressar à partida.</li>
</ol>
<h2>O que o robô tem de saber fazer</h2>
<p>O algoritmo não sabe nada de motores nem sensores. O robô real tem de dar estas quatro funções; as direções são absolutas (<code>0</code> norte, <code>1</code> este, <code>2</code> sul, <code>3</code> oeste).</p>
<pre><code>class Robo:
    def ler_paredes(self): ...      # [n, e, s, o] com True onde há parede
    def andar(self, d): ...         # virar para d e avançar um quadrado (30 cm)
    def quadrado_preto(self): ...   # sensor de cor por baixo do robô
    def recuar(self, d): ...        # voltar ao quadrado de onde veio</code></pre>
<h2>Testar sem robô</h2>
<p>O ficheiro traz um robô simulado e um labirinto em texto. Corre no computador com Python:</p>
<pre><code>python3 exemplos/explorar.py
visitados: 11 de 11 | buracos: [(1, 1)] | passos: 22</code></pre>
<p>Foi testado também em 300 labirintos gerados ao acaso: visitou todos os quadrados alcançáveis, evitou os buracos e acabou na partida. Ainda não correu no robô.</p>
<h2>O código completo</h2>
<p>Ficheiro: <a href="exemplos/explorar.py">exemplos/explorar.py</a>.</p>
<pre><code>{code}</code></pre>"""
    return "Algoritmo de exploração", "Como o robô explora um labirinto que nunca viu, em Python que corre no MicroPython.", body


def sidebar(cur):
    groups = []
    for g in dict.fromkeys(p[2] for p in PAGES):
        lis = []
        for f, label, grp in PAGES:
            if grp == g:
                cur_attr = ' aria-current="page"' if f == cur else ""
                lis.append(f'<li><a href="{f}"{cur_attr}>{label}</a></li>')
        for href, label in EXTRA.get(g, []):
            lis.append(f'<li><a href="{href}">{label}</a></li>')
        groups.append(f'<h2 class="group">{g}</h2><ul>{"".join(lis)}</ul>')
    groups.append('<h2 class="group">Em breve</h2><ul>' + "".join(f'<li><span class="soon">{s}</span></li>' for s in SOON) + "</ul>")
    return "".join(groups)


def page(f, title, h1, lead, body):
    body, items = add_ids(body)
    i = [p[0] for p in PAGES].index(f)
    prev, nxt = PAGES[i - 1] if i > 0 else None, PAGES[i + 1] if i + 1 < len(PAGES) else None
    pager = '<nav class="pager" aria-label="Páginas">'
    pager += f'<a class="prev" href="{prev[0]}"><span>Anterior</span>{prev[1]}</a>' if prev else "<span></span>"
    pager += f'<a class="next" href="{nxt[0]}"><span>Seguinte</span>{nxt[1]}</a>' if nxt else "<span></span>"
    pager += "</nav>"
    toc = "".join(f'<li><a href="#{a}">{t}</a></li>' for a, t in items)
    group = PAGES[i][2]
    side = sidebar(f)
    doc = f"""<!doctype html>
<html lang="pt">
	<head>
		<meta charset="UTF-8">
		<meta name="viewport" content="width=device-width, initial-scale=1.0">
		<meta name="description" content="{DESC[f]}">
		<title>{plain(title)}, 12MHZ docs</title>
{FONTS}
		<link rel="stylesheet" href="style.css">
		<script src="search.js" defer></script>
	</head>
	<body class="docs-page">
		<a class="skip" href="#main">Saltar para o conteúdo</a>
		<header class="topbar">
			<div class="topbar-inner">
				<a class="wordmark" href="index.html" aria-label="12MHZ, início">12MHZ <span>docs</span></a>
				{SEARCH}
				<a class="topbar-link" href="https://github.com/otzpt/Maze_12MHZ">GitHub</a>
			</div>
			<div class="wall" style="--at: 0px" aria-hidden="true"></div>
		</header>
		<div class="docs">
			<details class="menu-mobile">
				<summary>Menu: {plain(PAGES[i][1])}</summary>
				<nav aria-label="Documentação">{side}</nav>
			</details>
			<nav class="sidebar" aria-label="Documentação">{side}</nav>
			<main id="main" class="page">
				<header class="page-head">
					<h1>{h1}</h1>
					{f'<p class="lead">{lead}</p>' if lead else ''}
				</header>
				<article class="prose">
{body}
				</article>
				{pager}
			</main>
			<aside class="toc-col">
				{f'<nav class="contents" aria-labelledby="nesta"><h2 id="nesta">Nesta página</h2><ol>{toc}</ol></nav>' if items else ''}
			</aside>
		</div>
{FOOT}"""
    (NEW / f).write_text(curly(doc))
    # search entries: one per section
    entries = []
    parts = re.split(r'(<h2 id="[^"]+"[^>]*>.*?</h2>)', body, flags=re.S)
    entries.append({"url": f, "page": PAGES[i][1], "section": "", "text": plain(lead + " " + parts[0])[:600]})
    for j in range(1, len(parts), 2):
        hid = re.search(r'id="([^"]+)"', parts[j]).group(1)
        entries.append({"url": f + "#" + hid, "page": PAGES[i][1], "section": plain(parts[j]), "text": plain(parts[j + 1])[:600]})
    return entries


index = []
for f, label, grp in PAGES:
    if f == "index.html":
        continue
    if f == "algoritmo.html":
        h1, lead, body = algoritmo()
        title = h1
    else:
        h1, lead, body = from_old(f)
        title = re.search(r"<title>(.*?)</title>", (OLD / f).read_text(), re.S).group(1).strip()
    index += page(f, title, h1, lead, body)
    print("wrote", f)
index.insert(0, {"url": "index.html", "page": "Início", "section": "Simulação", "text": "Um robô sozinho num labirinto que nunca viu. Simulação do algoritmo de exploração, guias, 3,3 V, equipa."})
(NEW / "search.json").write_text(json.dumps(index, ensure_ascii=False))
print("wrote search.json,", len(index), "entries")

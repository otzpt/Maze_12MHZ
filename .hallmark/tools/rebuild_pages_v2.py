"""Wrap the old guide pages' content in the new Hallmark chrome, keeping every word."""
import re, sys
from pathlib import Path

OLD, NEW = Path(sys.argv[1]), Path(sys.argv[2])
NAV = [("codigo.html", "Código"), ("IDE.html", "Upload"), ("git_use.html", "Git"), ("AI.html", "IA"), ("about.html", "Equipa")]
CURRENT = {"otzpt.html": "about.html", "santo.html": "about.html"}
DESC = {
    "codigo.html": "Resumo de MicroPython na Raspberry Pi Pico para o robô da equipa 12MHZ.",
    "IDE.html": "Como instalar o MicroPython na Pico e enviar o código para o robô.",
    "git_use.html": "O mínimo de git para a equipa 12MHZ trabalhar no mesmo repositório.",
    "AI.html": "Como a equipa 12MHZ usa IA: website ou editor, e como pedir.",
    "about.html": "A equipa 12MHZ e a competição RoboCupJunior Rescue Maze.",
    "otzpt.html": "otzpt, programador da equipa 12MHZ.",
    "santo.html": "Santo, modelador 3D da equipa 12MHZ.",
}
HEAD = """<!doctype html>
<html lang="pt">
	<head>
		<meta charset="UTF-8">
		<meta name="viewport" content="width=device-width, initial-scale=1.0">
		<meta name="description" content="{desc}">
		<title>{title}</title>
		<link rel="preconnect" href="https://api.fontshare.com">
		<link rel="preconnect" href="https://fonts.googleapis.com">
		<link href="https://api.fontshare.com/v2/css?f[]=clash-display@600&display=swap" rel="stylesheet">
		<link href="https://fonts.googleapis.com/css2?family=Onest:wght@400;500&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">
		<link rel="stylesheet" href="style.css">
	</head>
	<body>
		<a class="skip" href="#main">Saltar para o conteúdo</a>
		<header class="site-nav">
			<nav class="container bar" aria-label="Site">
				<a class="wordmark" href="index.html" aria-label="12MHZ, início">12MHZ</a>
				<ul class="nav-links">
{links}
				</ul>
			</nav>
			<div class="container"><div class="wall" style="--at: 0px" aria-hidden="true"></div></div>
		</header>
"""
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

def curly(text):
    # Typographic quotes in prose only: leave <pre>/<code> and tag attributes alone.
    parts = re.split(r"(<pre>.*?</pre>|<code>.*?</code>|<[^>]+>)", text, flags=re.S)
    out = []
    for p in parts:
        if p.startswith("<"):
            out.append(p)
        else:
            out.append(re.sub(r'"([^"]*)"', "“\\1”", p))
    out = "".join(out)
    # Project names typed in capitals are names (brand), not labels.
    return re.sub(r'<a href="([^"]+)">([A-Z][A-Z0-9_-]{4,})</a>', r'<a class="brand-name" href="\1">\2</a>', out)

def body_of(src):
    b = re.search(r"<body>(.*)</body>", src, re.S).group(1)
    b = re.sub(r"\s*<nav class=\"site\".*?</nav>", "", b, flags=re.S)
    return b.strip()

def slug(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", re.sub(r"<[^>]+>", "", t)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")

def contents(body):
    items, used = [], set()
    def add_id(m):
        attrs, text = m.group(1), m.group(2)
        idm = re.search(r'id="([^"]+)"', attrs)
        hid = idm.group(1) if idm else slug(text)
        while hid in used: hid += "-2"
        used.add(hid)
        items.append((hid, re.sub(r"<[^>]+>", "", text).strip()))
        return m.group(0) if idm else f'<h2 id="{hid}"{attrs}>{text}</h2>'
    body = re.sub(r"<h2([^>]*)>(.*?)</h2>", add_id, body, flags=re.S)
    lis = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in items)
    return body, f'<nav class="contents" aria-labelledby="nesta"><h2 id="nesta">Nesta página</h2><ol>{lis}</ol></nav>'

def guide(name, src):
    b = body_of(src)
    h1 = re.search(r"<h1>(.*?)</h1>", b, re.S)
    rest = b[h1.end():].lstrip()
    lead = re.match(r"<p>.*?</p>", rest, re.S)
    head = f"<h1>{h1.group(1)}</h1>"
    if lead:
        head += "\n" + lead.group(0).replace("<p>", '<p class="lead">', 1)
        rest = rest[lead.end():]
    rest, toc = contents(rest.strip())
    return f"""		<main id="main" class="container doc">
			<header class="doc-head">
{head}
			</header>
			{toc}
			<article class="prose">
{rest}
			</article>
		</main>
"""

def profile(name, src):
    b = body_of(src)
    hdr = re.search(r"<header>(.*?)</header>", b, re.S).group(1)
    hdr = re.sub(r"<nav>(.*?)</nav>", lambda m: '<nav aria-label="Nesta página"><ul class="toc">'
                 + "".join(f"<li>{a}</li>" for a in re.findall(r"<a [^>]*>.*?</a>", m.group(1))) + "</ul></nav>", hdr, flags=re.S)
    hdr = re.sub(r"<p>", '<p class="lead">', hdr, count=1)
    main = re.search(r"<main>(.*?)</main>", b, re.S).group(1)
    back = re.search(r"<footer>(.*?)</footer>", b, re.S).group(1).strip().replace("<p>", '<p class="back">', 1)
    return f"""		<main id="main" class="container doc doc--profile">
			<header class="doc-head">
{hdr.strip()}
			</header>
			<div class="prose">
{main.strip()}
{back}
			</div>
		</main>
"""

for f in ["codigo.html", "IDE.html", "git_use.html", "AI.html", "about.html", "otzpt.html", "santo.html"]:
    src = (OLD / f).read_text()
    title = re.search(r"<title>(.*?)</title>", src, re.S).group(1).strip()
    cur = CURRENT.get(f, f)
    links = "\n".join(f'\t\t\t\t\t<li><a href="{h}"' + (' aria-current="page"' if h == cur else "") + f">{t}</a></li>" for h, t in NAV)
    middle = profile(f, src) if "<main>" in src else guide(f, src)
    (NEW / f).write_text(HEAD.format(desc=DESC[f], title=title, links=links) + "\n" + curly(middle) + FOOT)
    print("wrote", f)

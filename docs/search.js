// Procura na documentação: filtra search.json (uma entrada por secção) enquanto se escreve.
// SIMPLIFICATION: procura linear em todas as entradas. Chega para dezenas de páginas;
// acima disso, um índice invertido. A interface não muda quando isso acontecer.
(() => {
	const form = document.querySelector('.search');
	if (!form) return;
	const input = form.querySelector('input');
	const list = form.querySelector('.search-results');
	form.hidden = false;

	const norm = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
	let entradas = null, ativo = -1;

	async function carregar() {
		if (entradas) return entradas;
		try {
			const r = await fetch('search.json');
			entradas = (await r.json()).map((e) => ({ ...e, alvo: norm(e.page + ' ' + e.section + ' ' + e.text) }));
		} catch {
			entradas = [];
		}
		return entradas;
	}

	function excerto(texto, termos) {
		const t = norm(texto);
		const i = Math.max(0, ...termos.map((q) => t.indexOf(q)));
		const ini = Math.max(0, i - 40);
		return (ini > 0 ? '…' : '') + texto.slice(ini, ini + 110).trim() + '…';
	}

	function fechar() { list.hidden = true; list.textContent = ''; input.setAttribute('aria-expanded', 'false'); ativo = -1; }

	function marcar(i) {
		const itens = [...list.querySelectorAll('a')];
		if (!itens.length) return;
		ativo = (i + itens.length) % itens.length;
		itens.forEach((a, j) => a.toggleAttribute('data-ativo', j === ativo));
		itens[ativo].scrollIntoView({ block: 'nearest' });
	}

	async function procurar() {
		const termos = norm(input.value).split(/\s+/).filter((t) => t.length > 1);
		if (!termos.length) { fechar(); return; }
		const todas = await carregar();
		const achadas = todas
			.filter((e) => termos.every((q) => e.alvo.includes(q)))
			.map((e) => ({ e, peso: termos.reduce((p, q) => p + (norm(e.section + ' ' + e.page).includes(q) ? 2 : 0), 0) }))
			.sort((a, b) => b.peso - a.peso)
			.slice(0, 8);
		list.textContent = '';
		if (!achadas.length) {
			const li = document.createElement('li'); li.className = 'empty'; li.textContent = 'Nada encontrado.'; list.append(li);
		}
		for (const { e } of achadas) {
			const li = document.createElement('li');
			const a = document.createElement('a'); a.href = e.url;
			const t = document.createElement('strong'); t.textContent = e.section ? e.page + ': ' + e.section : e.page;
			const p = document.createElement('span'); p.textContent = excerto(e.text, termos);
			a.append(t, p); li.append(a); list.append(li);
		}
		list.hidden = false; input.setAttribute('aria-expanded', 'true'); ativo = -1;
	}

	input.addEventListener('input', procurar);
	input.addEventListener('focus', carregar, { once: true });
	input.addEventListener('keydown', (ev) => {
		if (ev.key === 'ArrowDown') { ev.preventDefault(); marcar(ativo + 1); }
		else if (ev.key === 'ArrowUp') { ev.preventDefault(); marcar(ativo - 1); }
		else if (ev.key === 'Escape') { fechar(); input.blur(); }
	});
	form.addEventListener('submit', (ev) => {
		ev.preventDefault();
		const a = list.querySelectorAll('a')[ativo < 0 ? 0 : ativo];
		if (a) location.href = a.href;
	});
	document.addEventListener('keydown', (ev) => {
		if (ev.key === '/' && !/input|textarea/i.test(document.activeElement.tagName)) { ev.preventDefault(); input.focus(); }
	});
	document.addEventListener('click', (ev) => { if (!form.contains(ev.target)) fechar(); });
})();

// Simulação do Rescue Maze: um robô explora um labirinto novo a cada prova.
// O algoritmo é o mesmo de exemplos/explorar.py: ir ao quadrado por visitar
// mais próximo (procura em largura no mapa que o robô já conhece) e, no fim,
// voltar à partida. O robô só sabe o que já sentiu; o resto está no escuro.
(() => {
	const canvas = document.getElementById('sim');
	if (!canvas || !canvas.getContext) return;
	const ctx = canvas.getContext('2d');

	const W = 10, H = 7;
	const DX = [0, 1, 0, -1], DY = [-1, 0, 1, 0];
	const NOME = ['norte', 'este', 'sul', 'oeste'];
	// Tempo simulado de um robô real (suposição, mostrada na página).
	const SEG_QUADRADO = 2, SEG_POCA = 4, SEG_VIRAR = 1, LIMITE = 8 * 60;
	// Tempo da animação, em ms.
	const MS_QUADRADO = 230, MS_POCA = 520, MS_VIRAR = 120;

	const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
	const el = (id) => document.getElementById(id);
	const ui = { visitados: el('sim-visitados'), vitimas: el('sim-vitimas'), buracos: el('sim-buracos'), tempo: el('sim-tempo'), log: el('sim-log'), estado: el('sim-estado'), pausa: el('sim-pausa'), novo: el('sim-novo'), rapido: el('sim-rapido') };

	let C = {};
	function lerCores() {
		const s = getComputedStyle(document.documentElement);
		const v = (n) => s.getPropertyValue(n).trim();
		C = { floor: v('--color-paper'), fog: v('--color-ink'), rule: v('--color-rule'), wall: v('--color-wall'), hole: v('--color-hole'), silver: v('--color-silver'), puddle: v('--color-puddle'), victim: v('--color-error'), found: v('--color-success'), robot: v('--color-ink'), robotFace: v('--color-paper'), stage: v('--color-ink') };
	}

	const k = (x, y) => x + ',' + y;
	const rand = (n) => Math.floor(Math.random() * n);

	// ---- o labirinto verdadeiro (o robô não o vê) ----
	let M;
	function gerar() {
		const paredes = [];
		for (let y = 0; y < H; y++) { paredes.push([]); for (let x = 0; x < W; x++) paredes[y].push([true, true, true, true]); }
		const abrir = (x, y, d) => { paredes[y][x][d] = false; paredes[y + DY[d]][x + DX[d]][(d + 2) % 4] = false; };
		const dentro = (x, y) => x >= 0 && x < W && y >= 0 && y < H;
		const visto = new Set([k(0, H - 1)]); const pilha = [[0, H - 1]];
		while (pilha.length) {
			const [x, y] = pilha[pilha.length - 1];
			const op = [0, 1, 2, 3].filter((d) => dentro(x + DX[d], y + DY[d]) && !visto.has(k(x + DX[d], y + DY[d])));
			if (!op.length) { pilha.pop(); continue; }
			const d = op[rand(op.length)]; abrir(x, y, d);
			visto.add(k(x + DX[d], y + DY[d])); pilha.push([x + DX[d], y + DY[d]]);
		}
		for (let i = 0; i < 14; i++) { // alguns ciclos, como num labirinto real
			const x = rand(W), y = rand(H), d = rand(4);
			if (dentro(x + DX[d], y + DY[d])) abrir(x, y, d);
		}
		const tipo = {}; const livres = [];
		for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (!(x === 0 && y === H - 1)) livres.push([x, y]);
		const tirar = () => livres.splice(rand(livres.length), 1)[0];
		// Um buraco só fica onde não corta o labirinto: todos os outros quadrados continuam alcançáveis.
		const ligado = () => {
			const vis = new Set([k(0, H - 1)]); const fila = [[0, H - 1]];
			while (fila.length) {
				const [x, y] = fila.pop();
				for (let d = 0; d < 4; d++) {
					const nx = x + DX[d], ny = y + DY[d], nk = k(nx, ny);
					if (!paredes[y][x][d] && !vis.has(nk) && tipo[nk] !== 'buraco') { vis.add(nk); fila.push([nx, ny]); }
				}
			}
			let buracos = 0; for (const t of Object.values(tipo)) if (t === 'buraco') buracos++;
			return vis.size === W * H - buracos;
		};
		for (let n = 0, tent = 0; n < 3 && tent < 200; tent++) {
			const i = rand(livres.length), [x, y] = livres[i];
			tipo[k(x, y)] = 'buraco';
			if (ligado()) { livres.splice(i, 1); n++; } else delete tipo[k(x, y)];
		}
		for (let i = 0; i < 4; i++) { const [x, y] = tirar(); tipo[k(x, y)] = 'poca'; }
		for (let i = 0; i < 2; i++) { const [x, y] = tirar(); tipo[k(x, y)] = 'checkpoint'; }
		const vitimas = new Map(); // "x,y,d" -> encontrada?
		let tentativas = 0;
		while (vitimas.size < 5 && tentativas++ < 500) {
			const x = rand(W), y = rand(H), d = rand(4);
			if (paredes[y][x][d] && tipo[k(x, y)] !== 'buraco') vitimas.set(x + ',' + y + ',' + d, false);
		}
		M = { paredes, tipo, vitimas, partida: [0, H - 1] };
	}

	// ---- o que o robô sabe ----
	let R;
	function novoRobo() {
		const [x, y] = M.partida;
		R = { x, y, dir: 0, mapa: new Map(), buracos: new Set(), fila: [], modo: 'explorar', fim: false, seg: 0, rasto: [[x, y]], eventos: new Set(), anim: null, px: x, py: y, ang: 0 };
	}

	function abertos(q) {
		const [x, y] = q, p = R.mapa.get(k(x, y)), out = [];
		for (let d = 0; d < 4; d++) if (!p[d]) { const v = [x + DX[d], y + DY[d]]; if (!R.buracos.has(k(v[0], v[1]))) out.push([d, v]); }
		return out;
	}

	// Procura em largura pelos quadrados conhecidos (igual a procurar() no Python).
	function procurar(chegou) {
		const ini = [R.x, R.y]; const fila = [ini]; const veio = new Map([[k(ini[0], ini[1]), null]]);
		for (let i = 0; i < fila.length; i++) {
			let q = fila[i];
			if (chegou(q)) {
				const passos = [];
				while (veio.get(k(q[0], q[1]))) { const [a, d] = veio.get(k(q[0], q[1])); passos.push(d); q = a; }
				return passos.reverse();
			}
			if (!R.mapa.has(k(q[0], q[1]))) continue;
			for (const [d, v] of abertos(q)) if (!veio.has(k(v[0], v[1]))) { veio.set(k(v[0], v[1]), [q, d]); fila.push(v); }
		}
		return null;
	}

	function registar(texto) {
		if (!ui.log) return;
		const li = document.createElement('li'); li.textContent = texto;
		ui.log.prepend(li);
		while (ui.log.children.length > 6) ui.log.lastChild.remove();
	}
	const mmss = (s) => String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(Math.floor(s % 60)).padStart(2, '0');

	function sentir() {
		const { x, y } = R; const key = k(x, y);
		if (!R.mapa.has(key)) {
			R.mapa.set(key, M.paredes[y][x].slice());
			for (let d = 0; d < 4; d++) {
				const vk = x + ',' + y + ',' + d;
				if (M.vitimas.has(vk) && !M.vitimas.get(vk)) { M.vitimas.set(vk, true); registar('Vítima na parede a ' + NOME[d] + ' de (' + x + ', ' + y + ').'); }
			}
			const t = M.tipo[key];
			if (t === 'checkpoint') registar('Checkpoint em (' + x + ', ' + y + '). O mapa fica guardado.');
			if (t === 'poca') registar('Poça em (' + x + ', ' + y + '): mais devagar.');
		}
	}

	function planear() {
		sentir();
		let rota = R.modo === 'explorar' ? procurar((q) => !R.mapa.has(k(q[0], q[1]))) : null;
		if (rota === null && R.modo === 'explorar') {
			R.modo = 'voltar'; registar('Nada mais por visitar. Voltar à partida.');
		}
		if (R.modo === 'voltar') rota = procurar((q) => q[0] === M.partida[0] && q[1] === M.partida[1]);
		R.fila = rota || [];
		if (R.modo === 'voltar' && !R.fila.length) terminar();
	}

	function terminar() {
		R.fim = true;
		const txt = 'De volta à partida. ' + R.mapa.size + ' quadrados em ' + mmss(R.seg) + (R.seg <= LIMITE ? ', dentro dos 8 minutos.' : ', acima dos 8 minutos.');
		registar(txt);
		if (ui.estado) ui.estado.textContent = 'Simulação terminada. ' + txt;
	}

	// Um passo lógico: devolve a animação a fazer (ou null).
	function proximo() {
		if (R.fim) return null;
		if (!R.fila.length) { planear(); if (R.fim || !R.fila.length) return null; }
		const d = R.fila[0];
		if (R.dir !== d) {
			const voltas = (d - R.dir + 4) % 4 === 2 ? 2 : 1;
			R.seg += SEG_VIRAR * voltas;
			const de = R.dir; R.dir = d;
			return { tipo: 'virar', de, para: d, ms: MS_VIRAR * voltas };
		}
		R.fila.shift();
		const nx = R.x + DX[d], ny = R.y + DY[d], t = M.tipo[k(nx, ny)];
		const de = [R.x, R.y];
		if (t === 'buraco') {
			R.buracos.add(k(nx, ny)); R.fila = []; R.seg += SEG_QUADRADO * 2;
			registar('Quadrado preto em (' + nx + ', ' + ny + '). Recuar.');
			return { tipo: 'buraco', de, para: [nx, ny], ms: MS_QUADRADO * 2 };
		}
		R.x = nx; R.y = ny; R.rasto.push([nx, ny]);
		const lento = t === 'poca';
		R.seg += lento ? SEG_POCA : SEG_QUADRADO;
		if (!R.mapa.has(k(nx, ny))) R.fila = []; // chegou a um quadrado novo: sentir e planear outra vez
		return { tipo: 'andar', de, para: [nx, ny], ms: lento ? MS_POCA : MS_QUADRADO };
	}

	// ---- desenho ----
	let tam = 0, margem = 0, dpr = 1;
	function medir() {
		dpr = Math.min(window.devicePixelRatio || 1, 2);
		const w = canvas.clientWidth;
		margem = Math.max(6, Math.round(w * 0.012));
		tam = (w - margem * 2) / W;
		canvas.height = Math.round((tam * H + margem * 2) * dpr);
		canvas.width = Math.round(w * dpr);
		canvas.style.height = (tam * H + margem * 2) + 'px';
		ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
	}
	const X = (x) => margem + x * tam, Y = (y) => margem + y * tam;

	function desenhar() {
		const w = canvas.width / dpr, h = canvas.height / dpr;
		ctx.clearRect(0, 0, w, h);
		ctx.fillStyle = C.floor; ctx.fillRect(X(0), Y(0), tam * W, tam * H);
		for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
			const t = M.tipo[k(x, y)];
			if (t) {
				ctx.fillStyle = t === 'buraco' ? C.hole : t === 'poca' ? C.puddle : C.silver;
				ctx.fillRect(X(x) + 1, Y(y) + 1, tam - 2, tam - 2);
			}
		}
		// grelha dos quadrados
		ctx.strokeStyle = C.rule; ctx.lineWidth = 1; ctx.beginPath();
		for (let x = 1; x < W; x++) { ctx.moveTo(X(x) + 0.5, Y(0)); ctx.lineTo(X(x) + 0.5, Y(H)); }
		for (let y = 1; y < H; y++) { ctx.moveTo(X(0), Y(y) + 0.5); ctx.lineTo(X(W), Y(y) + 0.5); }
		ctx.stroke();
		// o que o robô ainda não viu fica no escuro
		for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
			if (R.mapa.has(k(x, y)) || R.buracos.has(k(x, y))) continue;
			ctx.globalAlpha = 0.62; ctx.fillStyle = C.fog; ctx.fillRect(X(x), Y(y), tam + 0.5, tam + 0.5); ctx.globalAlpha = 1;
		}
		// paredes: finas onde o robô não as conhece, grossas onde já as sentiu
		const grossa = Math.max(3, tam * 0.07);
		for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
			const p = M.paredes[y][x];
			for (let d = 0; d < 4; d++) {
				// cada parede desenha-se uma vez: pelo quadrado a sul/este dela, ou na borda
				if (!p[d] || !(d === 0 || d === 3 || (d === 1 && x === W - 1) || (d === 2 && y === H - 1))) continue;
				const conhecida = R.mapa.has(k(x, y)) || R.mapa.has(k(x + DX[d], y + DY[d]));
				const x0 = X(x + (d === 1 ? 1 : 0)), y0 = Y(y + (d === 2 ? 1 : 0));
				const x1 = d === 0 || d === 2 ? X(x + 1) : x0, y1 = d === 1 || d === 3 ? Y(y + 1) : y0;
				ctx.strokeStyle = C.wall; ctx.lineCap = 'square';
				ctx.lineWidth = conhecida ? grossa : 2; ctx.globalAlpha = conhecida ? 1 : 0.55;
				ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke(); ctx.globalAlpha = 1;
			}
		}
		// vítimas nas paredes
		for (const [vk, achada] of M.vitimas) {
			const [x, y, d] = vk.split(',').map(Number);
			const s = tam * 0.22, cx = X(x) + tam / 2 + DX[d] * (tam / 2 - grossa - s / 2), cy = Y(y) + tam / 2 + DY[d] * (tam / 2 - grossa - s / 2);
			ctx.fillStyle = achada ? C.found : C.victim; ctx.globalAlpha = achada ? 1 : 0.8;
			ctx.fillRect(cx - s / 2, cy - s / 2, s, s); ctx.globalAlpha = 1;
		}
		// rasto
		if (R.rasto.length > 1) {
			ctx.strokeStyle = C.puddle; ctx.lineWidth = Math.max(2, tam * 0.05); ctx.lineJoin = 'round'; ctx.globalAlpha = 0.55; ctx.beginPath();
			R.rasto.forEach(([x, y], i) => { const px = X(x) + tam / 2, py = Y(y) + tam / 2; i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); });
			ctx.lineTo(X(R.px) + tam / 2, Y(R.py) + tam / 2); ctx.stroke(); ctx.globalAlpha = 1;
		}
		// partida
		ctx.strokeStyle = C.wall; ctx.lineWidth = 2; ctx.setLineDash([4, 4]);
		ctx.strokeRect(X(M.partida[0]) + tam * 0.12, Y(M.partida[1]) + tam * 0.12, tam * 0.76, tam * 0.76); ctx.setLineDash([]);
		// robô
		const r = tam * 0.3, cx = X(R.px) + tam / 2, cy = Y(R.py) + tam / 2;
		ctx.save(); ctx.translate(cx, cy); ctx.rotate(R.ang * Math.PI / 2);
		ctx.fillStyle = C.robot; ctx.fillRect(-r, -r, r * 2, r * 2);
		ctx.fillStyle = C.robotFace; ctx.beginPath(); ctx.moveTo(0, -r * 0.75); ctx.lineTo(r * 0.5, -r * 0.05); ctx.lineTo(-r * 0.5, -r * 0.05); ctx.closePath(); ctx.fill();
		ctx.restore();
		// painel
		let achadas = 0; for (const v of M.vitimas.values()) if (v) achadas++;
		let alcancaveis = 0; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (M.tipo[k(x, y)] !== 'buraco') alcancaveis++;
		if (ui.visitados) ui.visitados.textContent = R.mapa.size;
		if (ui.vitimas) ui.vitimas.textContent = achadas + '/' + M.vitimas.size;
		let total = 0; for (const t of Object.values(M.tipo)) if (t === 'buraco') total++;
		if (ui.buracos) ui.buracos.textContent = R.buracos.size + '/' + total;
		if (ui.tempo) ui.tempo.textContent = mmss(R.seg);
	}

	// ---- ciclo ----
	let pausado = false, escondido = false, rapido = false, ultimo = 0, espera = 0;
	const ease = (t) => 1 - Math.pow(1 - t, 3);
	function aplicar(a, t) {
		if (a.tipo === 'virar') {
			let delta = a.para - a.de; if (delta > 2) delta -= 4; if (delta < -2) delta += 4;
			R.ang = a.de + delta * ease(t);
		} else if (a.tipo === 'andar') {
			R.px = a.de[0] + (a.para[0] - a.de[0]) * ease(t); R.py = a.de[1] + (a.para[1] - a.de[1]) * ease(t); R.ang = R.dir;
		} else { // buraco: entra meio quadrado e volta
			const s = t < 0.5 ? t * 2 : (1 - t) * 2;
			R.px = a.de[0] + (a.para[0] - a.de[0]) * 0.45 * s; R.py = a.de[1] + (a.para[1] - a.de[1]) * 0.45 * s;
		}
	}
	function quadro(agora) {
		requestAnimationFrame(quadro);
		const dt = Math.min(agora - (ultimo || agora), 100); ultimo = agora;
		if (pausado || escondido) return;
		const vel = rapido ? 4 : 1;
		if (R.fim) {
			espera += dt * vel;
			if (espera > 6000) reiniciar();
			return;
		}
		if (!R.anim) { const a = proximo(); if (!a) { desenhar(); return; } R.anim = a; R.anim.t = 0; }
		R.anim.t += dt * vel / R.anim.ms;
		const t = Math.min(R.anim.t, 1); aplicar(R.anim, t);
		if (t >= 1) { R.px = R.x; R.py = R.y; R.ang = R.dir; R.anim = null; }
		desenhar();
	}

	function instantaneo() { // sem animação: corre a prova toda e mostra o fim
		let guarda = 5000;
		while (!R.fim && guarda--) { const a = proximo(); if (!a && !R.fim) break; }
		R.px = R.x; R.py = R.y; R.ang = R.dir; desenhar();
	}

	function reiniciar() {
		espera = 0; gerar(); novoRobo();
		if (ui.log) ui.log.textContent = '';
		if (ui.estado) ui.estado.textContent = '';
		registar('Labirinto novo. O robô parte de (0, ' + (H - 1) + ').');
		if (reduce) instantaneo(); else desenhar();
	}

	lerCores(); medir();
	addEventListener('resize', () => { medir(); desenhar(); });
	matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', () => { lerCores(); desenhar(); });
	ui.novo?.addEventListener('click', reiniciar);
	ui.pausa?.addEventListener('click', () => {
		pausado = !pausado;
		ui.pausa.textContent = pausado ? 'Continuar' : 'Pausar';
		ui.pausa.setAttribute('aria-pressed', String(pausado));
	});
	ui.rapido?.addEventListener('click', () => { rapido = !rapido; ui.rapido.setAttribute('aria-pressed', String(rapido)); });
	document.addEventListener('visibilitychange', () => { escondido = document.hidden; });
	if ('IntersectionObserver' in window) new IntersectionObserver(([e]) => { escondido = !e.isIntersecting || document.hidden; }).observe(canvas);
	if (reduce && ui.pausa) { ui.pausa.hidden = true; ui.rapido.hidden = true; }

	document.documentElement.classList.add('js');
	reiniciar();
	if (!reduce) requestAnimationFrame(quadro);
})();

/* Abertura da página inicial: 175 chamados em pilha que se organizam nos sete processos.
   Organizados, eles seguem vivos: entram pela barra de governança, são encaminhados e saem em indicadores,
   e cada processo se transforma no próprio símbolo ao passar o mouse, ou sozinho de tempos em tempos.
   As posições organizadas vêm do próprio HTML (cada .vaga), então o desenho acompanha qualquer tela. */
(() => {
  const secao = document.querySelector('.abre');
  const tela = secao?.querySelector('canvas');
  const ctx = tela?.getContext('2d');
  if (!ctx) return;

  const POR_GRUPO = 25;
  const vagas = [...secao.querySelectorAll('.vaga')];
  const fila = secao.querySelector('.fila');
  const total = vagas.length * POR_GRUPO;
  const calmo = matchMedia('(prefers-reduced-motion: reduce)');
  const bilhete = new Path2D('M-9-8H9a3 3 0 0 1 3 3v2.4a2.6 2.6 0 0 0 0 5.2V5a3 3 0 0 1-3 3H-9a3 3 0 0 1-3-3V2.6a2.6 2.6 0 0 0 0-5.2V-5a3 3 0 0 1 3-3z');
  const PILHA = [[238, 132, 80], [138, 161, 191], [216, 108, 58], [92, 118, 152], [138, 161, 191], [70, 95, 130], [238, 132, 80]];
  const ORDEM = [[121, 231, 197], [105, 214, 181], [142, 240, 211]];
  const FUNDO = [16, 32, 52];

  let semente = 7;                                   // sorteio fixo: a pilha é sempre a mesma
  const sorte = () => (semente = (semente * 16807) % 2147483647) / 2147483647;
  // inversa aproximada da curva normal: espalha as peças por igual dentro do monte
  const curva = u => { const t = Math.sqrt(-2 * Math.log(Math.min(u, 1 - u))); return Math.sign(u - .5) * (t - (2.515517 + .802853 * t + .010328 * t * t) / (1 + 1.432788 * t + .189269 * t * t + .001308 * t ** 3)); };

  const pecas = Array.from({ length: total }, (_, i) => ({
    x: 0, y: 0, a: 0, vx: 0, vy: 0, va: 0, cor: 0, e: 1, fase: 'espera', quando: 0,
    px: .47 * curva((i + .5) / total) + (sorte() - .5) * .05, py: 1 - ((i * .618034 + sorte() * .05) % 1), pa: (sorte() - .5) * 2.6, pe: 1.02 + sorte() * .3,
    cp: PILHA[Math.floor(sorte() * PILHA.length)], co: ORDEM[Math.floor(sorte() * ORDEM.length)], g: 0, k: 0, i
  }));
  pecas.sort((p, q) => q.py - p.py);                 // as de baixo primeiro, as de cima por último
  const lugares = pecas.map((_, i) => i).sort((p, q) => Math.sin(p * 12.9898) - Math.sin(q * 12.9898));
  pecas.forEach((p, i) => { p.g = Math.floor(lugares[i] / POR_GRUPO); p.k = lugares[i] % POR_GRUPO; });

  let L = 0, A = 0, base = 0, dpr = 1, escO = 1, estado = +secao.dataset.estado, mouse = null, foco = -1;
  let rodando = false, visivel = true, antes = 0, tempo = 0, proxima = 1.4, mexeu = false;

  // cada cor é desenhada uma vez e depois só copiada: bem mais leve em computador simples
  const prontas = new Map();
  function peca(r, g, b, borda) {
    const chave = (r >> 3) << 14 | (g >> 3) << 8 | (b >> 3) << 3 | borda;
    let s = prontas.get(chave);
    if (!s) {
      if (prontas.size > 900) prontas.clear();
      const z = 2.1 * dpr;
      s = document.createElement('canvas'); s.width = Math.ceil(27 * z); s.height = Math.ceil(19 * z); s.z = z;
      const c = s.getContext('2d');
      c.setTransform(z, 0, 0, z, s.width / 2, s.height / 2);
      c.fillStyle = `rgb(${r},${g},${b})`; c.fill(bilhete);
      if (borda) { c.globalAlpha = borda / 4; c.lineWidth = 1.5; c.strokeStyle = '#0d182b'; c.stroke(bilhete); }
      prontas.set(chave, s);
    }
    return s;
  }

  /* ---------- governança em movimento ---------- */
  const PI = Math.PI, LARANJA = [244, 140, 86];
  const barras = [...fila.querySelectorAll('.fila-barra')];
  const links = vagas.map(v => v.closest('a'));
  let grupos = [], barra = [];

  // cada processo vira um desenho feito com os próprios 25 chamados: [x, y, giro], na medida da vaga (138 x 98)
  const arco = (cx, cy, r, de, ate, n, fecha) => Array.from({ length: n }, (_, i) => { const t = de + (ate - de) * i / (fecha ? n : n - 1); return [cx + r * Math.cos(t), cy + r * Math.sin(t), t + PI / 2]; });
  const reta = (x1, y1, x2, y2, n) => Array.from({ length: n }, (_, i) => [x1 + (x2 - x1) * i / (n - 1), y1 + (y2 - y1) * i / (n - 1), Math.atan2(y2 - y1, x2 - x1)]);
  const SIMBOLOS = [
    // central de serviços: fone de atendimento
    { e: .62, p: [...arco(0, 2, 41, PI, 2 * PI, 11), ...reta(-41, 13, -41, 31, 3), ...reta(-31, 13, -31, 31, 3), ...reta(41, 13, 41, 31, 3), ...reta(31, 13, 31, 31, 3), [28, 44, PI * .82], [12, 48, 0]] },
    // incidentes: alerta
    { e: .62, p: [...reta(5, -41, 46, 31, 6), ...reta(48, 44, -48, 44, 8), ...reta(-46, 31, -5, -41, 6), ...reta(0, -14, 0, 14, 4), [0, 28, 0]] },
    // requisições: visto
    { e: .74, p: [...reta(-48, 4, -18, 34, 5), ...reta(-38, -6, -18, 14, 3), ...reta(-10, 36, 52, -34, 9), ...reta(-9, 15, 42, -43, 8)] },
    // problemas: lupa
    { e: .64, p: [...arco(-12, -10, 34, 0, 2 * PI, 15, true), ...reta(16, 17, 45, 45, 4), ...reta(23, 11, 51, 39, 4), [-26, -17, -PI / 3], [-18, -26, -PI / 6]] },
    // mudanças: troca
    { e: .66, p: [...reta(-46, -22, 38, -22, 6), ...reta(26, -42, 45, -26, 3), ...reta(26, -2, 45, -18, 3), ...reta(46, 22, -38, 22, 6), ...reta(-26, 2, -45, 18, 3), ...reta(-26, 42, -45, 26, 3), [40, -22, 0]] },
    // nível de serviço: relógio
    { e: .64, p: [...arco(0, 0, 45, -PI / 2, 1.5 * PI, 18, true), ...reta(0, -27, 0, 0, 4), ...reta(11, 7, 23, 15, 2), [0, 0, 0]] },
    // melhoria contínua: degraus
    { e: .8, p: [0, 1, 2, 3, 4].flatMap(c => Array.from({ length: 2 * c + 1 }, (_, l) => [-50 + c * 25, 45 - l * 11.2, 0])) }
  ];
  // quem está à esquerda no grupo vai para a esquerda do desenho: menos cruzamento no caminho
  const casa = SIMBOLOS.map(s => {
    const pontos = s.p.map(([x, y, a]) => ({ x, y, a: Math.atan(Math.tan(a)) })).sort((a, b) => a.x - b.x), mapa = [];
    for (let c = 0; c < 5; c++) pontos.slice(c * 5, c * 5 + 5).sort((a, b) => a.y - b.y).forEach((q, l) => { mapa[c + l * 5] = q; });
    return mapa;
  });

  const forma = vagas.map(() => 0);                  // 1 enquanto o grupo mostra o desenho
  const viajantes = [];                              // chamados a caminho: entrando pela governança ou saindo em indicadores
  let vez = -1, trocaEm = 0, chega = 0, ondaEm = 0, onda = null;

  function medirMovimento(s, v) {
    grupos = v.map(r => ({ x: r.left - s.left + 69 * escO, y: r.top - s.top + 49 * escO }));
    barra = barras.map(b => { const r = b.getBoundingClientRect(); return { x: r.left - s.left, y: r.top - s.top + r.height / 2 }; });
    pecas.forEach(lugar); limparViajantes();
  }
  function lugar(p) { const r = grupos[p.g]; p.ox = r.x + (p.k % 5 - 2) * 28.5 * escO; p.oy = r.y + (Math.floor(p.k / 5) - 2) * 20.5 * escO; }
  function limparViajantes() { for (const v of viajantes) v.luz?.remove(); viajantes.length = 0; }

  function recomecar(novo) {                         // a cada troca entre sustentação e governança
    limparViajantes(); onda = null; vez = -1; chega = 1.9; trocaEm = 3.6; ondaEm = 1.75;
    forma.fill(0); links.forEach(a => a.classList.remove('viva'));
    for (const p of pecas) { p.f = p.fn = 0; if (!novo) p.quente = false; }
  }

  function formar(g, v) {
    if (forma[g] === v) return;
    forma[g] = v; links[g].classList.toggle('viva', !!v);
    for (const p of pecas) if (p.g === g) { p.fn = v; p.fq = tempo + (p.k % 5) * .035 + sorte() * .1; }
  }

  function clarao(i, classe, x) {                    // luz que acompanha o chamado por dentro da barra
    const luz = document.createElement('i'); luz.className = classe; if (x !== undefined) luz.style.left = x + 'px';
    barras[i].append(luz); return luz;
  }
  function chegar() {
    const livres = grupos.map((_, g) => g).filter(g => !forma[g] && !viajantes.some(v => v.entra && v.g === g));
    if (!livres.length) return;
    const g = livres[Math.floor(sorte() * livres.length)], c = Math.floor(sorte() * 5);
    viajantes.push({ entra: true, g, c, x: -30, y: barra[0].y, tx: grupos[g].x + (c - 2) * 28.5 * escO, e: escO, cor: LARANJA, alfa: 1, v: 760 + sorte() * 260, luz: clarao(0, 'farol') });
  }
  function encaixar(v) {                             // a coluna desce uma posição e o mais antigo sai resolvido
    const col = pecas.filter(p => p.g === v.g && p.k % 5 === v.c).sort((a, b) => a.k - b.k), p = col[4];
    const perto = barra[1].y - p.oy < 130;           // no celular, a fileira de cima não alcança a barra: some antes
    viajantes.push({ x: p.x, y: p.y, y0: p.y, e: p.e, cor: p.co, alfa: 1, v: 20, ate: perto ? barra[1].y : p.y + 34 * escO, perto });
    for (const q of col) if (q !== p) q.k += 5;
    Object.assign(p, { k: v.c, x: v.tx, y: barra[0].y + 6, a: 0, vx: 0, vy: 60, va: 0, e: escO * 1.25, cor: 0, quente: true });
    col.forEach(lugar);
  }

  function moverGovernanca(dt) {
    if ((chega -= dt) < 0) { chega = .16 + sorte() * .34; chegar(); }
    for (let i = viajantes.length; i--;) {
      const v = viajantes[i];
      if (v.entra) {
        v.x += v.v * dt;
        v.luz.style.transform = `translateX(${Math.min(v.x, v.tx) - barra[0].x}px)`; v.luz.style.opacity = v.x > barra[0].x - 10 ? 1 : 0;
        if (v.x >= v.tx) { viajantes.splice(i, 1); v.luz.classList.add('fim'); setTimeout(() => v.luz.remove(), 260); if (!forma[v.g]) encaixar(v); }
      } else {
        v.v += 620 * dt; v.y += v.v * dt;
        const t = Math.min(1, (v.y - v.y0) / (v.ate - v.y0)); v.alfa = v.perto ? 1 - .62 * Math.min(1, t * 2.2) : 1 - t;
        if (t >= 1) { viajantes.splice(i, 1); if (v.perto) { const l = clarao(1, 'pulso', v.x - barra[1].x); l.addEventListener('animationend', () => l.remove()); } }
      }
    }
    if (foco >= 0) { forma.forEach((_, g) => formar(g, g === foco ? 1 : 0)); vez = foco; trocaEm = 1.2; }
    else if ((trocaEm -= dt) < 0) {
      const aberto = forma.indexOf(1);
      if (aberto >= 0) { formar(aberto, 0); trocaEm = 1.6; } else { vez = (vez + 1) % vagas.length; formar(vez, 1); trocaEm = 2.6; }
    }
    for (const p of pecas) if (p.fn !== p.f && tempo >= p.fq) p.f = p.fn;
    if ((ondaEm -= dt) < 0) { ondaEm = Infinity; onda = -160; }          // uma onda só, quando todos chegam
    if (onda !== null && (onda += (L + 320) / 1.75 * dt) > L + 420) onda = null;
  }

  function alvoOrdem(p) {
    if (!p.f) return [p.ox, p.oy, 0, escO];
    const q = casa[p.g][p.k], r = grupos[p.g];
    return [r.x + q.x * escO, r.y + q.y * escO, q.a, escO * SIMBOLOS[p.g].e];
  }
  function naOnda(p) {                               // [força, giro] da onda nesta peça
    if (onda === null || p.f) return [0, 0];
    const d = (p.x + (p.y - grupos[0].y) * .55 - onda) / 78, g = Math.exp(-d * d);
    return g < .01 ? [0, 0] : [g, -d * g * .3];
  }
  function copiar(s, x, y, e, alfa) {
    const z = e * dpr / s.z; ctx.globalAlpha = alfa; ctx.setTransform(z, 0, 0, z, x * dpr, y * dpr);
    ctx.drawImage(s, -s.width / 2, -s.height / 2); ctx.globalAlpha = 1;
  }
  function desenharFundo() {                         // sombras da onda e chamados a caminho, por baixo das peças
    if (onda !== null) for (const p of pecas) { const [g] = naOnda(p); if (g > .05) copiar(peca(5, 12, 24, 0), p.x + 5 * g, p.y - 4 * g, p.e * (1 + .2 * g), .8 * g); }
    for (const v of viajantes) copiar(peca(...v.cor, 0), v.x, v.y, v.e, Math.max(0, v.alfa) * (foco >= 0 && !v.entra ? .45 : 1));
  }

  const posicao = () => Math.round(vagas[0].getBoundingClientRect().top - secao.getBoundingClientRect().top);

  function medir() {
    const s = secao.getBoundingClientRect(), f = fila.getBoundingClientRect();
    L = s.width; A = s.height; base = posicao(); dpr = Math.min(2, devicePixelRatio || 1); prontas.clear();
    tela.width = Math.round(L * dpr); tela.height = Math.round(A * dpr);
    const v = vagas.map(e => e.getBoundingClientRect());
    escO = v[0].width / 138; medirMovimento(s, v);
    const chao = f.bottom - s.top - 4, topo = f.height * .96, meia = Math.min(L * .42, 600), escP = Math.max(.86, Math.min(1.42, L / 1000));
    for (const p of pecas) {
      const d = Math.max(-1.25, Math.min(1.25, p.px));
      p.mx = L / 2 + d * meia;
      p.my = chao - 9 * escP - (1 - p.py) * topo * Math.exp(-(d * d) / .42);
      p.me = p.pe * escP;
    }
  }

  const alvo = p => estado ? alvoOrdem(p) : [p.mx, p.my, p.pa, p.me];

  function assentar() {                              // sem movimento: vai direto para o lugar
    for (const p of pecas) { [p.x, p.y, p.a, p.e] = alvo(p); p.vx = p.vy = p.va = 0; p.cor = estado; p.fase = 'mola'; }
  }

  function cairTudo() {
    pecas.forEach((p, i) => {
      p.x = p.mx + (sorte() - .5) * 220; p.y = -30 - sorte() * 160; p.a = p.pa + (sorte() - .5) * 5; p.e = p.me;
      p.vx = p.vy = 0; p.va = (p.pa - p.a) * 1.6; p.cor = 0; p.fase = 'espera'; p.quando = tempo + i * .0072;
    });
  }

  function marcar(v) {
    estado = v; secao.dataset.estado = v; foco = -1; recomecar(v);
    for (const b of secao.querySelectorAll('[data-estado-botao]')) b.setAttribute('aria-pressed', String(+b.dataset.estadoBotao === v));
  }

  function mudar(novo, motivo) {
    if (motivo) mexeu = true;
    if (novo === estado) return;
    marcar(novo);
    if (calmo.matches) { assentar(); desenhar(); return; }
    for (const p of pecas) {
      p.fase = 'espera';
      p.quando = tempo + (novo ? p.g * .17 + p.k * .009 : sorte() * .3);
      p.depois = novo ? 'mola' : 'queda';
    }
    ligar();
  }

  function passo(dt) {
    let quieto = !estado;
    if (estado) moverGovernanca(dt);
    for (const p of pecas) {
      const [tx, ty, ta, te] = alvo(p);
      if (p.fase === 'espera') {
        quieto = false;
        if (tempo < p.quando) continue;
        p.fase = p.depois || 'queda'; p.depois = null;
        if (p.fase === 'queda') p.va += (sorte() - .5) * 6;
      }
      if (p.fase === 'queda') {                      // cai com peso e assenta na pilha
        quieto = false;
        p.vy += 2900 * dt; p.y += p.vy * dt; p.x += (tx - p.x) * Math.min(1, 7 * dt); p.a += (ta - p.a) * Math.min(1, 6 * dt); p.e += (te - p.e) * Math.min(1, 9 * dt);
        if (p.y >= ty) { p.y = ty; p.vy *= -.2; if (Math.abs(p.vy) < 90) { p.fase = 'mola'; p.vy = p.vx = p.va = 0; } }
      } else if (p.fase === 'mola') {
        const k = estado ? 92 : 130, c = estado ? 14.5 : 20;
        let fx = (tx - p.x) * k - p.vx * c, fy = (ty - p.y) * k - p.vy * c;
        if (!estado && mouse) {                      // a pilha é instável: o mouse espalha
          const dx = p.x - mouse.x, dy = p.y - mouse.y, d = Math.hypot(dx, dy) || 1;
          if (d < 120) { const f = (1 - d / 120) ** 2 * 26000; fx += dx / d * f; fy += dy / d * f; p.va += (dx > 0 ? 1 : -1) * f * dt * .0016; }
        }
        p.vx += fx * dt; p.vy += fy * dt; p.x += p.vx * dt; p.y += p.vy * dt;
        p.va += ((ta - p.a) * 90 - p.va * 13) * dt; p.a += p.va * dt; p.e += (te - p.e) * Math.min(1, 8 * dt);
        if (Math.abs(p.vx) + Math.abs(p.vy) > 1.5 || Math.abs(tx - p.x) + Math.abs(ty - p.y) > .4 || Math.abs(p.a - ta) > .004) quieto = false;
      }
      p.cor += (estado - p.cor) * Math.min(1, (estado && p.quente ? .95 : 4.6) * dt);
      if (Math.abs(p.cor - estado) > .01) quieto = false;
    }
    if (!estado) {                                   // a fila não para: de tempos em tempos chega mais um
      quieto = false;
      if ((proxima -= dt) < 0) {
        proxima = .55 + sorte() * .9;
        const p = pecas[total - 1 - Math.floor(sorte() * 46)];
        if (p.fase === 'mola') { p.y = -24; p.x = p.mx + (sorte() - .5) * 90; p.vy = 0; p.a += 2; p.fase = 'queda'; }
      }
    }
    return quieto;
  }

  function desenhar() {
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, tela.width, tela.height);
    if (estado) desenharFundo();
    for (const p of pecas) {
      if (p.y < -40) continue;
      let luz = 0, e = p.e, sobe = 0, gira = 0;
      if (estado) {
        const [g, a] = naOnda(p); sobe = 17 * g; gira = a; e *= 1 + .2 * g; luz = p.f ? .14 : .66 * g;
        if (foco >= 0) luz += p.g === foco ? .16 : -.52;
        else if (mouse) { const d2 = ((p.x - mouse.x) ** 2 + (p.y - mouse.y) ** 2) / 3400; if (d2 < 6) { luz += .72 * Math.exp(-d2); e *= 1 + .16 * Math.exp(-d2); } }
      }
      luz = Math.max(-.8, Math.min(.85, luz));
      const de = p.quente ? LARANJA : p.cp;            // quem acabou de chegar vem laranja e esfria até o verde
      const tom = i => { const v = de[i] + (p.co[i] - de[i]) * p.cor; return (v + (luz > 0 ? (255 - v) * luz : (FUNDO[i] - v) * -luz)) | 0; };
      const s = peca(tom(0), tom(1), tom(2), Math.round((1 - p.cor) * 4)), z = e * dpr / s.z;
      const cos = Math.cos(p.a + gira) * z, sen = Math.sin(p.a + gira) * z;
      ctx.setTransform(cos, sen, -sen, cos, p.x * dpr, (p.y - sobe) * dpr);
      ctx.drawImage(s, -s.width / 2, -s.height / 2);
    }
  }

  function quadro(agora) {
    if (!rodando) return;
    const dt = Math.min(.032, (agora - antes) / 1000 || .016); antes = agora; tempo += dt;
    const quieto = passo(dt / 2) & passo(dt / 2);
    desenhar();
    if (!visivel || (quieto && !mouse)) { rodando = false; return; }
    requestAnimationFrame(quadro);
  }
  function ligar() {
    if (base !== posicao()) { medir(); if (!rodando) assentar(); }   // o texto acima mudou de altura
    if (!rodando && visivel && !calmo.matches) { rodando = true; antes = performance.now(); requestAnimationFrame(quadro); } else if (calmo.matches) desenhar();
  }

  secao.addEventListener('pointermove', e => {
    if (e.pointerType !== 'mouse') return;
    const s = secao.getBoundingClientRect(); mouse = { x: e.clientX - s.left, y: e.clientY - s.top }; ligar();
  });
  secao.addEventListener('pointerleave', () => { mouse = null; ligar(); });
  vagas.forEach((v, g) => {
    const a = v.closest('a');
    for (const [ev, val] of [['pointerenter', g], ['focus', g], ['pointerleave', -1], ['blur', -1]]) a.addEventListener(ev, () => { foco = val; if (ev === 'focus') mudar(1, true); ligar(); });
  });
  for (const b of secao.querySelectorAll('[data-estado-botao]')) b.addEventListener('click', () => mudar(+b.dataset.estadoBotao, true));
  for (const p of secao.querySelectorAll('.pal')) for (const ev of ['pointerenter', 'click']) p.addEventListener(ev, e => { if (ev === 'click' || e.pointerType === 'mouse') mudar(+p.dataset.ir, true); });
  for (const a of fila.querySelectorAll('.fila-barra')) a.addEventListener('focus', () => mudar(1, true));

  new ResizeObserver(() => { medir(); if (!rodando) { assentar(); desenhar(); } }).observe(secao);
  new IntersectionObserver(([e]) => { visivel = e.isIntersecting; if (visivel) ligar(); }).observe(secao);

  function comecar() {
    if (document.hidden) {                           // aba em segundo plano: espera a pessoa chegar
      document.addEventListener('visibilitychange', comecar, { once: true });
      return;
    }
    medir();
    let volta = false;
    try { volta = sessionStorage.getItem('abertura') === '1'; sessionStorage.setItem('abertura', '1'); } catch (e) { /* sem armazenamento */ }
    if (calmo.matches || volta || scrollY > secao.offsetHeight * .6) { marcar(1); assentar(); desenhar(); ligar(); return; }
    marcar(0); cairTudo(); ligar();
    setTimeout(() => { if (!mexeu) mudar(1); }, 2700);
  }
  (document.fonts?.ready || Promise.resolve()).then(comecar);
})();

/* Estudos: filtro por área, e o antes/depois de cada figura. */
(() => {
  const grade = document.querySelector('.grade');
  if (!grade) return;
  const cartoes = [...grade.querySelectorAll('.est')];
  const calmo = matchMedia('(prefers-reduced-motion: reduce)');
  const chaves = [...document.querySelectorAll('.comparar [data-todos]')];
  const texto = document.querySelector('.area-txt');
  const base = new Map(cartoes.map(c => [c, false]));
  const pinta = c => c.querySelector('.painel').classList.toggle('dep', base.get(c));
  const marca = v => chaves.forEach(b => b.setAttribute('aria-pressed', String((b.dataset.todos === '1') === v)));
  let sozinho = true;

  // cada figura mostra o antes e, quando o cartão está à vista, passa para o depois
  const olho = new IntersectionObserver(es => {
    for (const e of es) if (e.isIntersecting) {
      olho.unobserve(e.target);
      setTimeout(() => { if (sozinho) { base.set(e.target, true); pinta(e.target); marca(true); } }, calmo.matches ? 0 : 750);
    }
  }, { threshold: .55 });
  cartoes.forEach(c => olho.observe(c));

  for (const c of cartoes) {
    const p = c.querySelector('.painel');
    c.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') p.classList.toggle('dep', !base.get(c)); });
    c.addEventListener('pointerleave', () => pinta(c));
  }
  for (const b of chaves) b.addEventListener('click', () => {
    sozinho = false; const v = b.dataset.todos === '1'; marca(v);
    cartoes.filter(c => !c.hidden).forEach((c, i) => setTimeout(() => { base.set(c, v); pinta(c); }, calmo.matches ? 0 : i * 70));
    cartoes.filter(c => c.hidden).forEach(c => { base.set(c, v); pinta(c); });
  });

  const filtros = [...document.querySelectorAll('.filtros [data-area]')];
  for (const f of filtros) f.addEventListener('click', () => {
    const area = f.dataset.area;
    const aplicar = () => {
      filtros.forEach(b => b.setAttribute('aria-pressed', String(b === f)));
      grade.classList.toggle('filtrada', area !== 'todos');
      let q = 0;
      for (const c of cartoes) { c.hidden = area !== 'todos' && !c.dataset.area.split(' ').includes(area); q += !c.hidden; }
      const [nome, frase] = f.dataset.txt.split('|');
      texto.innerHTML = (nome ? `<b>${nome}</b> ` : '') + frase + (nome ? ` ${q} estudos.` : '');
    };
    if (!document.startViewTransition || calmo.matches) return aplicar();
    cartoes.forEach((c, i) => { c.style.viewTransitionName = 'est-' + i; });
    const passagem = document.startViewTransition(aplicar);
    passagem.ready.catch(() => {});
    passagem.finished.catch(() => {}).finally(() => cartoes.forEach(c => { c.style.viewTransitionName = ''; }));
  });
})();

/* Botão flutuante do WhatsApp: some na abertura e no contato, onde cobriria texto e já existe outro caminho. */
(() => {
  const botao = document.getElementById('wa-float');
  if (!botao) return;
  const vistas = new Set();
  const olho = new IntersectionObserver(es => {
    for (const e of es) { if (e.isIntersecting) vistas.add(e.target); else vistas.delete(e.target); }
    botao.classList.toggle('some', vistas.size > 0);
  }, { rootMargin: '0px 0px -12% 0px' });
  document.querySelectorAll('.abre, .selos, #contato').forEach(z => olho.observe(z));
})();

/* Contato: monta os links de e-mail e WhatsApp e o botão de copiar. */
(() => {
  const email = document.getElementById('email-card'), wa = document.getElementById('wa-card'), flutuante = document.getElementById('wa-float');
  if (email) {
    const m = email.dataset.u + '@' + email.dataset.d;
    email.href = 'mailto:' + m + '?subject=' + encodeURIComponent('Contato pelo portfólio');
    document.getElementById('email-text').textContent = m;
    const copiar = document.querySelector('.copiar');
    copiar.hidden = !navigator.clipboard;
    copiar.addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(m); copiar.textContent = 'Copiado'; } catch (e) { copiar.textContent = 'Selecione e copie'; getSelection().selectAllChildren(document.getElementById('email-text')); }
      setTimeout(() => { copiar.textContent = 'Copiar'; }, 2200);
    });
  }
  if (wa) {
    const num = wa.dataset.n;
    wa.href = 'https://wa.me/' + num + '?text=' + encodeURIComponent('Olá, Fabrício! Vi seu portfólio e gostaria de conversar.');
    wa.target = '_blank';
    document.getElementById('wa-text').textContent = '(' + num.slice(2, 4) + ') ' + num.slice(4, 9) + '-' + num.slice(9);
    if (flutuante) { flutuante.href = wa.href; flutuante.target = '_blank'; }
  }
})();

/* Abertura da página inicial: 175 chamados em pilha que se organizam nos sete processos.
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

  const posicao = () => Math.round(vagas[0].getBoundingClientRect().top - secao.getBoundingClientRect().top);

  function medir() {
    const s = secao.getBoundingClientRect(), f = fila.getBoundingClientRect();
    L = s.width; A = s.height; base = posicao(); dpr = Math.min(2, devicePixelRatio || 1); prontas.clear();
    tela.width = Math.round(L * dpr); tela.height = Math.round(A * dpr);
    const v = vagas.map(e => e.getBoundingClientRect());
    escO = v[0].width / 138;
    const chao = f.bottom - s.top - 4, topo = f.height * .96, meia = Math.min(L * .42, 600), escP = Math.max(.86, Math.min(1.42, L / 1000));
    for (const p of pecas) {
      const c = p.k % 5, l = Math.floor(p.k / 5), r = v[p.g];
      p.ox = r.left - s.left + (12 + c * 28.5) * escO;
      p.oy = r.top - s.top + (8 + l * 20.5) * escO;
      const d = Math.max(-1.25, Math.min(1.25, p.px));
      p.mx = L / 2 + d * meia;
      p.my = chao - 9 * escP - (1 - p.py) * topo * Math.exp(-(d * d) / .42);
      p.me = p.pe * escP;
    }
  }

  const alvo = p => estado ? [p.ox, p.oy, 0, escO] : [p.mx, p.my, p.pa, p.me];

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
    estado = v; secao.dataset.estado = v; foco = -1;
    for (const b of secao.querySelectorAll('[data-estado-botao]')) b.setAttribute('aria-pressed', String(+b.dataset.estadoBotao === v));
  }

  function mudar(novo, motivo) {
    if (motivo) mexeu = true;
    if (novo === estado) return;
    marcar(novo);
    if (calmo.matches) { assentar(); desenhar(); return; }
    for (const p of pecas) {
      p.fase = 'espera';
      p.quando = tempo + (novo ? p.g * .06 + sorte() * .34 : sorte() * .3);
      p.depois = novo ? 'mola' : 'queda';
    }
    ligar();
  }

  function passo(dt) {
    let quieto = true;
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
      p.cor += (estado - p.cor) * Math.min(1, 4.6 * dt);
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
    for (const p of pecas) {
      if (p.y < -40) continue;
      let luz = 0, e = p.e;
      if (estado) {                                  // a estrutura é firme: o mouse só ilumina
        if (foco >= 0) luz = p.g === foco ? .5 : -.52;
        else if (mouse) { const d2 = ((p.x - mouse.x) ** 2 + (p.y - mouse.y) ** 2) / 3400; if (d2 < 6) { luz = .72 * Math.exp(-d2); e *= 1 + .16 * Math.exp(-d2); } }
      }
      const tom = i => { const v = p.cp[i] + (p.co[i] - p.cp[i]) * p.cor; return (v + (luz > 0 ? (255 - v) * luz : (FUNDO[i] - v) * -luz)) | 0; };
      const s = peca(tom(0), tom(1), tom(2), Math.round((1 - p.cor) * 4)), z = e * dpr / s.z;
      const cos = Math.cos(p.a) * z, sen = Math.sin(p.a) * z;
      ctx.setTransform(cos, sen, -sen, cos, p.x * dpr, p.y * dpr);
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
    if (calmo.matches || volta || scrollY > secao.offsetHeight * .6) { marcar(1); assentar(); desenhar(); return; }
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

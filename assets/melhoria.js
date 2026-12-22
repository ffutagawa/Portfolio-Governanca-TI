/* Estudo "O chamado que volta todo mês": painel dos sete passos, gráficos e calculadora.
   Sem bibliotecas. Os números vêm de melhoria-dados.js, gerado a partir da base do estudo. */
(function () {
  const D = window.MC;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const calmo = matchMedia('(prefers-reduced-motion: reduce)');
  const NS = 'http://www.w3.org/2000/svg';
  const num = (v, casas = 0) => v.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas });

  function el(nome, attrs = {}, texto) {
    const n = document.createElementNS(NS, nome);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (texto !== undefined) n.textContent = texto;
    return n;
  }
  const linha = (pontos) => pontos.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join('');

  function hachura(id, cor) {
    const p = el('pattern', { id, width: 7, height: 7, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' });
    p.append(el('rect', { width: 2, height: 7, fill: cor }));
    const d = el('defs');
    d.append(p);
    return d;
  }

  /* Leitura por cima do gráfico: mouse, toque ou setas do teclado */
  function leitura({ caixa, svg, area, total, x, monta }) {
    const guia = el('line', { y1: area.t, y2: area.b, stroke: 'var(--eixo)', 'stroke-width': 1, visibility: 'hidden' });
    svg.append(guia);
    const dica = document.createElement('div');
    dica.className = 'mc-dica';
    dica.hidden = true;
    caixa.append(dica);
    let atual = -1;

    function mostra(i) {
      const n = total();
      if (i < 0 || i >= n) return;
      atual = i;
      guia.setAttribute('x1', x(i));
      guia.setAttribute('x2', x(i));
      guia.setAttribute('visibility', 'visible');
      dica.replaceChildren();
      const [titulo, itens] = monta(i);
      const s = document.createElement('strong');
      s.textContent = titulo;
      dica.append(s);
      for (const [rotulo, valor] of itens) {
        const d = document.createElement('div');
        const a = document.createElement('span');
        const b = document.createElement('b');
        a.textContent = rotulo;
        b.textContent = valor;
        d.append(a, b);
        dica.append(d);
      }
      dica.hidden = false;
      const margem = svg.getBoundingClientRect().left - caixa.getBoundingClientRect().left;
      const px = x(i) + margem;
      const esquerda = px + 14 + dica.offsetWidth > caixa.clientWidth ? px - 14 - dica.offsetWidth : px + 14;
      dica.style.transform = `translate(${Math.max(2, esquerda)}px, ${area.t + 34}px)`;
    }
    function some() {
      atual = -1;
      dica.hidden = true;
      guia.setAttribute('visibility', 'hidden');
    }
    const alvo = (e) => {
      const r = svg.getBoundingClientRect();
      const px = e.clientX - r.left;
      let melhor = -1;
      let dist = Infinity;
      for (let i = 0; i < total(); i++) {
        const d = Math.abs(x(i) - px);
        if (d < dist) { dist = d; melhor = i; }
      }
      return dist < 60 ? melhor : -1;
    };
    svg.addEventListener('pointermove', (e) => { const i = alvo(e); i < 0 ? some() : mostra(i); });
    svg.addEventListener('pointerdown', (e) => { const i = alvo(e); i < 0 ? some() : mostra(i); });
    svg.addEventListener('pointerleave', some);
    svg.addEventListener('blur', some);
    svg.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight') { e.preventDefault(); mostra(Math.min(total() - 1, atual + 1)); }
      if (e.key === 'ArrowLeft') { e.preventDefault(); mostra(atual < 0 ? total() - 1 : Math.max(0, atual - 1)); }
      if (e.key === 'Escape') some();
    });
    return some;
  }

  /* Redesenha quando a largura muda */
  function aoRedimensionar(caixa, desenha) {
    let largura = 0;
    new ResizeObserver(() => {
      if (Math.abs(caixa.clientWidth - largura) < 2) return;
      largura = caixa.clientWidth;
      if (largura) desenha();
    }).observe(caixa);
  }

  /* ------------------------------------------------------- cem chamados */
  const cem = $('[data-cem]');
  if (cem) {
    const celulas = $$('.mc-grade100 i', cem);
    const estados = {
      antes: [+cem.dataset.antes, 'de cada 100 eram repetidos, na média de doze meses'],
      depois: [+cem.dataset.depois, 'de cada 100 em novembro de 2026, seis meses depois']
    };
    const pinta = (ate, atraso) => celulas.forEach((c, i) => {
      c.style.transitionDelay = calmo.matches ? '0ms' : `${Math.max(0, atraso(i))}ms`;
      c.classList.toggle('r', i < ate);
    });
    const vai = (nome) => {
      const [n, texto] = estados[nome];
      pinta(n, nome === 'depois' ? (i) => (estados.antes[0] - i) * 24 : (i) => (i - estados.depois[0]) * 24);
      $('[data-cem-n]', cem).textContent = n;
      $('[data-cem-t]', cem).textContent = texto;
      $$('[data-estado]', cem).forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.estado === nome)));
    };
    $$('[data-estado]', cem).forEach((b) => b.addEventListener('click', () => vai(b.dataset.estado)));
    if (!calmo.matches) {
      pinta(0, () => 0);
      setTimeout(() => pinta(estados.antes[0], (i) => i * 26), 350);
    }
  }

  /* ------------------------------------------------------- os sete passos */
  const jornada = $('[data-jornada]');
  if (jornada && D) {
    const caixa = $('[data-grafico]', jornada);
    const abas = $$('[role="tab"]', jornada);
    const falas = $$('.mc-fala-item', jornada);
    const nums = $$('[data-nums] > div', jornada);
    const [volta, avanca] = $$('[data-anda]', jornada);
    const M = D.meses;
    const B = D.base;
    const ago = M.find((m) => m.m === '2026-08');
    const nov = M.find((m) => m.m === '2026-11');
    const p = (v) => `${Math.round(v)}%`;
    const metas = [['20%', 'meta para novembro', 'até'], ['80 h', 'meta para novembro', 'até'], ['88%', 'é o mínimo, não pode cair', ''], ['3,8', 'é o mínimo, não pode cair', '']];
    const QUADROS = {
      1: [['?', 'ninguém media'], ['?', 'ninguém media'], [p(B.sla), 'era só isto no relatório'], [num(B.satisfacao, 1), 'de 1 a 5']],
      2: [[p(B.p), 'média de doze meses'], [`${B.h} h`, 'por mês'], [p(B.sla), 'média de doze meses'], [num(B.satisfacao, 1), 'média de doze meses']],
      3: metas,
      4: metas,
      5: [[p(ago.p), 'em agosto, subiu'], [`${ago.h} h`, 'em agosto'], [p(ago.sla), 'o pior dos 18 meses'], [num(ago.satisfacao, 1), 'em agosto']],
      6: [[p(nov.p), `em novembro, eram ${p(B.p)}`], [`${nov.h} h`, `em novembro, eram ${B.h} h`], [p(nov.sla), `em novembro, era ${p(B.sla)}`], [num(nov.satisfacao, 1), `em novembro, era ${num(B.satisfacao, 1)}`]],
      7: [['25%', 'por dois meses toca o alarme', 'acima de'], ['100 h', 'pede atenção', 'acima de'], ['88%', 'pede atenção', 'abaixo de'], ['3,8', 'pede atenção', 'abaixo de']]
    };
    let passo = 1;
    let some = () => {};

    function desenha() {
      caixa.replaceChildren();
      const estilo = getComputedStyle(caixa);
      const W = Math.max(280, Math.floor(caixa.clientWidth - parseFloat(estilo.paddingLeft) - parseFloat(estilo.paddingRight)));
      const fino = W < 520;
      const L = 34;
      const Rm = fino ? 6 : 14;
      const T = 24;
      const hA = fino ? 62 : 76;
      const tB = T + hA + 46;
      const hB = fino ? 206 : 238;
      const H = tB + hB + 40;
      const SLOTS = 21;
      const passoX = (W - L - Rm) / SLOTS;
      const x = (i) => L + (i + 0.5) * passoX;
      const yA = (v) => T + hA - ((v - 78) / 20) * hA;
      const yB = (v) => tB + hB - (v / 50) * hB;
      const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, width: W, height: H, tabindex: 0, role: 'img', 'aria-label': 'Gráfico de junho de 2025 a novembro de 2026. Em cima, o SLA. Embaixo, a porcentagem de chamados repetidos, que cai de 38% para 19%. Use as setas para ler mês a mês.' });
      svg.append(hachura('mc-h1', 'var(--hachura)'));

      // grade, eixos e títulos
      for (const v of [80, 90]) {
        svg.append(el('line', { x1: L, x2: W - Rm, y1: yA(v), y2: yA(v), stroke: 'var(--grade)' }), el('text', { x: L - 7, y: yA(v) + 4, 'text-anchor': 'end' }, `${v}%`));
      }
      for (const v of [0, 10, 20, 30, 40, 50]) {
        svg.append(el('line', { x1: L, x2: W - Rm, y1: yB(v), y2: yB(v), stroke: v ? 'var(--grade)' : 'var(--eixo)' }));
        if (v % 20 === 0) svg.append(el('text', { x: L - 7, y: yB(v) + 4, 'text-anchor': 'end' }, `${v}%`));
      }
      svg.append(el('text', { x: L, y: 12, class: 'forte' }, 'SLA cumprido'));
      svg.append(el('text', { x: L, y: tB - 14, class: 'forte' }, 'Chamados repetidos, em % do total'));
      const nomes = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
      for (let i = 0; i < SLOTS; i++) {
        const mes = (5 + i) % 12;
        if (fino ? i % 3 === 0 : passoX > 27 || i % 2 === 0) svg.append(el('text', { x: x(i), y: tB + hB + 17, 'text-anchor': 'middle' }, nomes[mes]));
        if (i === 0 || mes === 0) svg.append(el('text', { x: x(i), y: tB + hB + 33, 'text-anchor': 'middle', class: 'forte' }, String(2025 + Math.floor((5 + i) / 12))));
      }

      const camada = (passos, ...filhos) => {
        const g = el('g', { class: 'mc-camada', 'data-on': passos.join(',') });
        g.append(...filhos);
        svg.append(g);
      };
      const referencia = (v, rotulo, xr, ancora = 'start') => [
        el('line', { x1: L, x2: W - Rm, y1: yB(v), y2: yB(v), stroke: 'var(--muted)', 'stroke-width': 1.5, 'stroke-dasharray': '6 4' }),
        el('text', { x: xr, y: yB(v) - 7, 'text-anchor': ancora, class: 'forte halo' }, rotulo)
      ];
      const traco = (serie, y, cor, anima) => {
        const a = { d: linha(serie.map(([i, v]) => [x(i), y(v)])), fill: 'none', stroke: cor, 'stroke-width': 2.5, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' };
        if (anima) { a.pathLength = 1; a['stroke-dasharray'] = 1; a.class = 'desenha'; }
        return el('path', a);
      };
      const ponto = (i, y, cor, r = 5) => el('circle', { cx: x(i), cy: y, r, fill: cor, stroke: 'var(--surface)', 'stroke-width': 2 });

      // fundo de cada momento
      camada([6], el('rect', { x: L, width: W - Rm - L, y: yB(D.faixa[1]), height: yB(D.faixa[0]) - yB(D.faixa[1]), fill: 'var(--rep)', opacity: 0.1 }),
        el('text', { x: L + 6, y: yB(D.faixa[1]) - 6, class: 'halo' }, fino ? 'faixa normal até então' : `faixa em que o número variava sozinho, de ${Math.round(D.faixa[0])}% a ${Math.round(D.faixa[1])}%`));
      camada([7], el('rect', { x: x(17.5), width: W - Rm - x(17.5), y: tB, height: hB, fill: 'url(#mc-h1)' }));
      camada([4], el('rect', { x: x(16.5), width: passoX, y: tB, height: hB, fill: 'url(#mc-h1)' }),
        el('text', { x: x(16.5) - 7, y: tB + 16, 'text-anchor': 'end' }, 'novembro'),
        el('text', { x: x(16.5) - 7, y: tB + 31, 'text-anchor': 'end' }, 'sem mudanças'));
      const onda = (a, b, n) => [
        el('rect', { x: x(a), width: x(b) - x(a), y: yB(0) - 23, height: 18, rx: 4, fill: 'var(--ok)' }),
        el('text', { x: (x(a) + x(b)) / 2, y: yB(0) - 10, 'text-anchor': 'middle', style: 'fill:#fff;font-weight:700' }, n)
      ];
      camada([4, 5], ...onda(11.55, 12.68, '1'), ...onda(12.76, 13.62, '2'), ...onda(14.24, 15.02, '3'),
        el('text', { x: x(11.45), y: yB(0) - 10, 'text-anchor': 'end', class: 'halo' }, fino ? 'ondas' : 'ondas de mudança'));

      // referências
      camada([2, 3], ...referencia(B.p, `média de ${Math.round(B.p)}%`, x(11.7)));
      camada([3, 4, 5, 6, 7], ...referencia(20, 'meta de 20%', L + 6));
      camada([7], ...referencia(25, 'alarme em 25%', L + 6));

      // séries
      const base = M.slice(0, 12);
      const projeto = M.slice(11);
      svg.append(traco(base.map((m, i) => [i, m.sla]), yA, 'var(--ok)'));
      camada([5, 6, 7], traco(projeto.map((m, i) => [i + 11, m.sla]), yA, 'var(--ok)', true));
      camada([2, 3, 4, 5, 6, 7], traco(base.map((m, i) => [i, m.p]), yB, 'var(--rep)'));
      camada([5, 6, 7], traco(projeto.map((m, i) => [i + 11, m.p]), yB, 'var(--rep)', true));

      // o que cada passo aponta
      camada([1], el('rect', { x: L, width: W - Rm - L, y: tB, height: hB, fill: 'var(--surface)' }), el('rect', { x: L, width: W - Rm - L, y: tB, height: hB, fill: 'url(#mc-h1)' }),
        el('text', { x: L + (W - Rm - L) / 2, y: tB + hB / 2 + 6, 'text-anchor': 'middle', class: 'forte halo', style: `font-size:${fino ? 16 : 20}px;stroke-width:9px` }, 'Isto ninguém media'));
      camada([1, 2, 3, 4], ponto(11, yA(base[11].sla), 'var(--ok)', 4), el('text', { x: x(11) + 11, y: yA(base[11].sla) + 4, class: 'forte halo' }, `perto de ${Math.round(B.sla)}%${fino ? '' : ', tudo verde'}`));
      camada([5], ponto(14, yB(ago.p), 'var(--rep)', 6), ponto(14, yA(ago.sla), 'var(--ok)', 5),
        el('text', { x: x(14), y: yA(ago.sla) + 19, 'text-anchor': 'middle', class: 'forte halo' }, `${Math.round(ago.sla)}%`),
        el('text', { x: fino ? W - Rm : x(14), y: yB(ago.p) - 32, 'text-anchor': fino ? 'end' : 'middle', class: 'forte halo' }, '3 de agosto'),
        el('text', { x: fino ? W - Rm : x(14), y: yB(ago.p) - 16, 'text-anchor': fino ? 'end' : 'middle', class: 'halo' }, 'CBS e IBS na nota'));
      camada([6], ponto(5, yB(M[5].p), 'var(--rep)', 5), el('text', { x: x(5), y: yB(M[5].p) + 21, 'text-anchor': 'middle', class: 'forte halo' }, `${Math.round(M[5].p)}% em nov/25`));
      camada([6, 7], ponto(17, yB(nov.p), 'var(--rep)', 6), ponto(17, yA(nov.sla), 'var(--ok)', 5),
        el('text', { x: x(17) + 10, y: yA(nov.sla) + 4, class: 'forte halo' }, `${Math.round(nov.sla)}%`));
      const fim = (dx, dy, ancora) => el('text', { x: x(17) + dx, y: yB(nov.p) + dy, 'text-anchor': ancora, class: 'forte halo', style: 'font-size:17px' }, `${Math.round(nov.p)}%`);
      camada([6], fim(11, 20, 'start'));
      camada([7], fim(-4, 24, 'end'));
      camada([7], el('line', { x1: x(18.5), x2: x(18.5), y1: tB + 38, y2: tB + hB, stroke: 'var(--ink)', 'stroke-width': 1.5 }),
        el('text', { x: W - Rm, y: tB + 15, 'text-anchor': 'end', class: 'forte halo' }, '1º de janeiro'),
        el('text', { x: W - Rm, y: tB + 30, 'text-anchor': 'end', class: 'halo' }, 'CBS em vigor'));

      caixa.append(svg);
      some = leitura({
        caixa, svg, x, area: { t: T, b: tB + hB }, total: () => (passo < 5 ? 12 : 18),
        monta: (i) => {
          const m = M[i];
          const itens = [['SLA', `${num(m.sla, 1)}%`]];
          if (passo > 1) itens.unshift(['Repetidos', `${num(m.p, 1)}%`], ['', `${m.rep} de ${m.ch} chamados`], ['Horas', `${m.h} h`]);
          return [m.r, itens];
        }
      });
      acende();
    }

    function acende() {
      $$('.mc-camada', caixa).forEach((g) => g.classList.toggle('on', g.dataset.on.split(',').includes(String(passo))));
    }

    function vai(n, foco) {
      passo = Math.min(7, Math.max(1, n));
      some();
      acende();
      abas.forEach((a, i) => {
        a.setAttribute('aria-selected', String(i + 1 === passo));
        a.classList.toggle('feito', i + 1 < passo);
        a.tabIndex = i + 1 === passo ? 0 : -1;
      });
      if (foco) abas[passo - 1].focus();
      falas.forEach((f, i) => { f.hidden = i + 1 !== passo; });
      nums.forEach((d, i) => {
        const [valor, nota, antes] = QUADROS[passo][i];
        const v = $('.v', d);
        v.replaceChildren();
        if (antes) {
          const s = document.createElement('small');
          s.textContent = `${antes} `;
          v.append(s);
        }
        v.append(valor);
        $('.n', d).textContent = nota;
        d.classList.toggle('vazio', valor === '?');
      });
      volta.disabled = passo === 1;
      avanca.textContent = passo === 7 ? 'Testar com seus números' : 'Próximo passo';
    }

    abas.forEach((a, i) => a.addEventListener('click', () => vai(i + 1)));
    $('[role="tablist"]', jornada).addEventListener('keydown', (e) => {
      const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (d) { e.preventDefault(); vai(passo + d, true); }
      if (e.key === 'Home') { e.preventDefault(); vai(1, true); }
      if (e.key === 'End') { e.preventDefault(); vai(7, true); }
    });
    volta.addEventListener('click', () => vai(passo - 1));
    avanca.addEventListener('click', () => {
      if (passo < 7) vai(passo + 1);
      else document.getElementById('calculadora').scrollIntoView();
    });
    vai(1);
    aoRedimensionar(caixa, desenha);
  }

  /* ------------------------------------------------------- aceite da IA */
  const quadroIA = $('[data-ia-grafico]');
  if (quadroIA && D) {
    const S = D.ia;
    const nomes = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
    const dia = (s) => `${+s.slice(8)} ${nomes[+s.slice(5, 7) - 1]}`;
    aoRedimensionar(quadroIA, () => {
      quadroIA.replaceChildren();
      const W = Math.max(270, Math.floor(quadroIA.clientWidth));
      const L = 42;
      const Rm = 12;
      const T = 14;
      const h = 176;
      const H = T + h + 26;
      const x = (i) => L + 8 + (i * (W - L - Rm - 16)) / (S.length - 1);
      const y = (v) => T + h - ((v - 60) / 40) * h;
      const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, width: W, height: H, tabindex: 0, role: 'img', 'aria-label': 'Aceite semanal das sugestões da IA. No fiscal, cai para 69% na semana de 3 de agosto, fica desligada por três semanas e volta acima de 80%. Use as setas para ler semana a semana.' });
      svg.append(hachura('mc-h2', 'var(--hachura)'));
      for (const v of [60, 70, 80, 90, 100]) {
        svg.append(el('line', { x1: L, x2: W - Rm, y1: y(v), y2: y(v), stroke: v === 60 ? 'var(--eixo)' : 'var(--grade)' }));
        if (v % 20 === 0) svg.append(el('text', { x: L - 7, y: y(v) + 4, 'text-anchor': 'end' }, `${v}%`));
      }
      const parou = S.findIndex((s) => s.f === null);
      const voltou = S.findIndex((s, i) => i > parou && s.f !== null);
      const a = (x(parou - 1) + x(parou)) / 2;
      const b = (x(voltou - 1) + x(voltou)) / 2;
      svg.append(el('rect', { x: a, width: b - a, y: T, height: h, fill: 'url(#mc-h2)' }));
      const estreito = W < 520;
      const onde = estreito ? { x: a + 7, 'text-anchor': 'start' } : { x: (a + b) / 2, 'text-anchor': 'middle' };
      svg.append(el('text', { ...onde, y: y(66), class: 'forte halo' }, 'desligada'), el('text', { ...onde, y: y(66) + 15, class: 'halo' }, 'três semanas'));
      svg.append(el('line', { x1: L, x2: W - Rm, y1: y(D.limite), y2: y(D.limite), stroke: 'var(--muted)', 'stroke-width': 1.5, 'stroke-dasharray': '6 4' }));
      svg.append(el('text', { x: W - Rm, y: y(D.limite) + 16, 'text-anchor': 'end', class: 'forte halo' }, `limite de ${D.limite}%`));
      let mes = '';
      S.forEach((s, i) => {
        const m = s.s.slice(5, 7);
        if (m !== mes) { mes = m; svg.append(el('text', { x: x(i), y: T + h + 18, 'text-anchor': i ? 'middle' : 'start' }, nomes[+m - 1])); }
      });
      const estilo = { fill: 'none', 'stroke-width': 2.5, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' };
      svg.append(el('path', { ...estilo, d: linha(S.map((s, i) => [x(i), y(s.d)])), stroke: 'var(--neutra)', 'stroke-width': 2 }));
      const trecho = (de, ate) => S.slice(de, ate).map((s, i) => [x(i + de), y(s.f)]);
      svg.append(el('path', { ...estilo, d: linha(trecho(0, parou)), stroke: 'var(--ok)' }), el('path', { ...estilo, d: linha(trecho(voltou, S.length)), stroke: 'var(--ok)' }));
      const q = parou - 1;
      svg.append(el('circle', { cx: x(q), cy: y(S[q].f), r: 5, fill: 'var(--ok)', stroke: 'var(--surface)', 'stroke-width': 2 }));
      svg.append(el('text', { x: x(q) - 10, y: y(S[q].f) + 5, 'text-anchor': 'end', class: 'forte halo' }, `${Math.round(S[q].f)}%`));
      quadroIA.append(svg);
      leitura({
        caixa: quadroIA, svg, x, area: { t: T, b: T + h }, total: () => S.length,
        monta: (i) => [`Semana de ${dia(S[i].s)}`, [['Fiscal', S[i].f === null ? 'desligada' : `${Math.round(S[i].f)}%`], ['Outros módulos', `${Math.round(S[i].d)}%`], ['Sugestões', String(S[i].fn + S[i].dn)]]]
      });
    });
  }

  /* ------------------------------------------------------- causas */
  const causas = $('[data-causas]');
  if (causas) {
    const botoes = $$('.mc-seletor [data-metrica]');
    const texto = $('[data-leitura-causas]');
    botoes.forEach((b) => b.addEventListener('click', () => {
      const metrica = b.dataset.metrica;
      if (causas.dataset.metrica === metrica) return;
      botoes.forEach((o) => o.setAttribute('aria-pressed', String(o === b)));
      const itens = $$('details', causas);
      const antes = new Map(itens.map((d) => [d, d.offsetTop]));
      causas.dataset.metrica = metrica;
      itens.sort((m, n) => (m.dataset.id === 'OUTRAS') - (n.dataset.id === 'OUTRAS') || n.dataset[metrica] - m.dataset[metrica]).forEach((d) => causas.append(d));
      texto.textContent = texto.dataset[metrica];
      if (calmo.matches) return;
      itens.forEach((d) => {
        const salto = antes.get(d) - d.offsetTop;
        if (salto) d.animate([{ transform: `translateY(${salto}px)` }, { transform: 'none' }], { duration: 420, easing: 'cubic-bezier(.2,.7,.2,1)' });
      });
    }));
  }

  /* ------------------------------------------------------- calculadora */
  const calc = $('[data-calc]');
  if (calc) {
    const campos = ['ch', 'rep', 'min', 'hora', 'red'];
    const caixa = (k) => $(`#c-${k}`, calc);
    const barra = (k) => $(`#c-${k}-r`, calc);
    const sai = (k, v) => { $(`[data-c="${k}"]`, calc).textContent = v; };
    const reais = (v) => v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 });
    const conta = () => {
      const v = Object.fromEntries(campos.map((k) => {
        const c = caixa(k);
        return [k, Math.min(+c.max, Math.max(0, parseFloat(c.value) || 0))];
      }));
      const horas = (v.ch * (v.rep / 100) * v.min) / 60;
      const gente = horas / 160;
      sai('horas', num(horas));
      sai('pessoas', horas < 1 ? 'Sem repetição, sem custo. Vale conferir se a causa está sendo registrada.'
        : gente < 0.95 ? `É ${num(gente * 100)}% do mês de uma pessoa.`
          : gente <= 1.08 ? 'É o mês inteiro de uma pessoa.' : `É o mês inteiro de ${num(gente, 1)} pessoas.`);
      sai('ano', reais(horas * v.hora * 12));
      sai('devolve', `${num(horas * (v.red / 100))} h`);
      sai('valor', reais(horas * (v.red / 100) * v.hora * 12));
    };
    campos.forEach((k) => {
      barra(k).addEventListener('input', () => { caixa(k).value = barra(k).value; conta(); });
      caixa(k).addEventListener('input', () => { barra(k).value = caixa(k).value; conta(); });
    });
    conta();
  }

  /* ------------------------------------------------------- menu acompanha a leitura */
  const menu = $('.mc-menu nav');
  if (menu) {
    const links = new Map($$('a', menu).map((a) => [a.hash.slice(1), a]));
    const marca = (id) => {
      links.forEach((a, k) => (k === id ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current')));
      const a = links.get(id);
      if (a) menu.scrollTo({ left: a.offsetLeft - menu.clientWidth / 2 + a.offsetWidth / 2, behavior: calmo.matches ? 'auto' : 'smooth' });
    };
    const olho = new IntersectionObserver((itens) => {
      const visto = itens.find((i) => i.isIntersecting);
      if (visto) marca(visto.target.id);
    }, { rootMargin: '-30% 0px -65% 0px' });
    links.forEach((_, id) => { const s = document.getElementById(id); if (s) olho.observe(s); });
  }
})();

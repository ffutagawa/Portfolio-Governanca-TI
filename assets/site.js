document.documentElement.classList.add('js');

/* Tema claro/escuro: modo "auto" segue o sistema; a escolha manual fica salva neste navegador */
(function () {
  const root = document.documentElement;
  const media = window.matchMedia('(prefers-color-scheme: dark)');
  // do automático, o primeiro clique vai para o tema contrário ao que está na tela
  const modes = media.matches ? ['auto', 'light', 'dark'] : ['auto', 'dark', 'light'];
  const names = { auto: 'Automático', light: 'Claro', dark: 'Escuro' };
  const icons = {
    auto: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 3v18" /><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/></svg>',
    light: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
    dark: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"/></svg>'
  };
  const read = () => { try { return localStorage.getItem('tema'); } catch (e) { return null; } };
  const save = (mode) => { try { mode === 'auto' ? localStorage.removeItem('tema') : localStorage.setItem('tema', mode); } catch (e) {} };
  let mode = modes.includes(read()) ? read() : 'auto';

  function apply() {
    root.dataset.theme = mode === 'auto' ? (media.matches ? 'dark' : 'light') : mode;
    root.dataset.mode = mode;
    if (button) {
      const next = modes[(modes.indexOf(mode) + 1) % modes.length];
      button.innerHTML = icons[mode] + '<span>Tema: ' + names[mode] + '</span>';
      button.setAttribute('aria-label', 'Tema: ' + names[mode] + '. Ativar: ' + names[next]);
    }
  }

  const row = document.querySelector('.top-row');
  const button = row ? document.createElement('button') : null;
  if (button) {
    button.type = 'button';
    button.className = 'theme-toggle';
    button.addEventListener('click', () => {
      mode = modes[(modes.indexOf(mode) + 1) % modes.length];
      save(mode);
      const antes = root.dataset.theme;
      const depois = mode === 'auto' ? (media.matches ? 'dark' : 'light') : mode;
      if (antes === depois || !document.startViewTransition || matchMedia('(prefers-reduced-motion: reduce)').matches) return apply();
      // o tema novo se abre em círculo a partir do botão
      const b = button.getBoundingClientRect(), x = b.left + b.width / 2, y = b.top + b.height / 2;
      const raio = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
      root.classList.add('trocando-tema');
      const passagem = document.startViewTransition(apply);
      passagem.ready.then(() => root.animate({ clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${raio}px at ${x}px ${y}px)`] }, { duration: 520, easing: 'cubic-bezier(.4, 0, .2, 1)', pseudoElement: '::view-transition-new(root)' })).catch(() => {});
      passagem.finished.catch(() => {}).finally(() => root.classList.remove('trocando-tema'));
    });
    row.append(button);
  }
  media.addEventListener('change', () => { if (mode === 'auto') apply(); });
  apply();
})();

const processBox = document.querySelector('[data-process]');

if (processBox) {
  const buttons = [...processBox.querySelectorAll('[data-view]')];
  const viewer = processBox.querySelector('[data-viewer]');
  const diagram = viewer.querySelector('.diagram-scroll');
  const image = diagram.querySelector('img');
  const scaleOutput = viewer.querySelector('[data-scale]');
  const dialog = processBox.querySelector('dialog');
  const dialogContent = dialog.querySelector('[data-dialog-content]');
  const fullButton = viewer.querySelector('[data-action="full"]');
  const zoomIn = viewer.querySelector('[data-action="in"]');
  const zoomOut = viewer.querySelector('[data-action="out"]');

  /* O desenho tem o tamanho de leitura em 100%. Se a tela for estreita demais para ele inteiro
     (celular), abre legível no começo do fluxo e a pessoa arrasta, em vez de encolher o texto. */
  const READABLE = 0.9;
  const MAX_ZOOM = 2;

  let scale = null;
  let touched = false;
  let fit = 1;
  let drag;
  let embeddedView;

  function updateZoom({ center = false } = {}) {
    if (!image.naturalWidth || !diagram.clientWidth) return;
    const previousWidth = image.getBoundingClientRect().width;
    const previousHeight = image.getBoundingClientRect().height;
    const centerX = (diagram.scrollLeft + diagram.clientWidth / 2) / previousWidth;
    const centerY = (diagram.scrollTop + diagram.clientHeight / 2) / previousHeight;
    fit = Math.min(1, diagram.clientWidth / image.naturalWidth);
    if (!touched) scale = fit < 0.75 ? READABLE : null;
    if (scale !== null) scale = Math.max(fit, scale);
    const effective = scale ?? fit;
    image.style.width = `${Math.floor(image.naturalWidth * effective)}px`;
    scaleOutput.value = `${Math.round(effective * 100)}%`;
    zoomOut.disabled = effective <= fit + 0.001;
    zoomIn.disabled = effective >= MAX_ZOOM;

    if (center && scale !== null) {
      diagram.scrollLeft = centerX * image.getBoundingClientRect().width - diagram.clientWidth / 2;
      diagram.scrollTop = centerY * image.getBoundingClientRect().height - diagram.clientHeight / 2;
    }
    if (scale === null) diagram.scrollTo(0, 0);
  }

  function changeZoom(direction) {
    touched = true;
    const current = scale ?? fit;
    const next = current * (direction === 1 ? 1.37 : 1 / 1.37);
    scale = next <= fit + 0.001 ? null : Math.min(MAX_ZOOM, next);
    updateZoom({ center: true });
  }

  function selectView(id) {
    for (const button of buttons) {
      const active = button.dataset.view === id;
      button.setAttribute('aria-pressed', String(active));
      document.getElementById(button.getAttribute('aria-controls')).hidden = !active;
    }
    if (id === 'tobe') updateZoom();
  }

  for (const button of buttons) {
    button.addEventListener('click', () => selectView(button.dataset.view));
  }
  selectView('tobe');
  image.addEventListener('load', () => updateZoom());
  new ResizeObserver(() => updateZoom()).observe(diagram);

  viewer.addEventListener('click', (event) => {
    switch (event.target.closest('button')?.dataset.action) {
      case 'in':
        changeZoom(1);
        break;
      case 'out':
        changeZoom(-1);
        break;
      case 'fit':
        touched = true;
        scale = null;
        updateZoom();
        break;
      case 'full':
        embeddedView = { scale, touched, left: diagram.scrollLeft, top: diagram.scrollTop };
        touched = true;
        dialogContent.append(viewer);
        dialog.showModal();
        scale = Math.max(READABLE, scale ?? fit, Math.min(MAX_ZOOM, diagram.clientWidth / image.naturalWidth));
        updateZoom();
        break;
    }
  });

  dialog.querySelector('[data-action="close"]').addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => {
    document.querySelector('#tobe').prepend(viewer);
    ({ scale, touched } = embeddedView);
    updateZoom();
    diagram.scrollTo(embeddedView.left, embeddedView.top);
    fullButton.focus({ preventScroll: true });
  });

  diagram.addEventListener('pointerdown', (event) => {
    if (event.pointerType !== 'mouse' || event.button !== 0) return;
    if (diagram.scrollWidth <= diagram.clientWidth && diagram.scrollHeight <= diagram.clientHeight) return;
    if (event.offsetX >= diagram.clientWidth && event.target === diagram) return;
    if (event.offsetY >= diagram.clientHeight && event.target === diagram) return;
    diagram.setPointerCapture(event.pointerId);
    diagram.classList.add('dragging');
    drag = { x: event.clientX, y: event.clientY, left: diagram.scrollLeft, top: diagram.scrollTop };
  });

  diagram.addEventListener('pointermove', (event) => {
    if (!drag) return;
    diagram.scrollLeft = drag.left + drag.x - event.clientX;
    diagram.scrollTop = drag.top + drag.y - event.clientY;
  });

  diagram.addEventListener('lostpointercapture', () => {
    drag = undefined;
    diagram.classList.remove('dragging');
  });
}

/* Abertura dos estudos: a figura mostra o antes, passa para o depois e obedece ao botão */
for (const caixa of document.querySelectorAll('[data-abre-fig]')) {
  const painel = caixa.querySelector('.painel');
  const chaves = [...caixa.querySelectorAll('[data-depois]')];
  let mexeu = false;
  const mudar = (v) => { painel.classList.toggle('dep', v); chaves.forEach((b) => b.setAttribute('aria-pressed', String((b.dataset.depois === '1') === v))); };
  chaves.forEach((b) => b.addEventListener('click', () => { mexeu = true; mudar(b.dataset.depois === '1'); }));
  const passar = () => setTimeout(() => { if (!mexeu) mudar(true); }, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 1300);
  if (document.hidden) document.addEventListener('visibilitychange', passar, { once: true }); else passar();   // aba em segundo plano: espera
}

/* Menu do estudo: marca a seção visível (o estudo de melhoria contínua tem o próprio) */
(() => {
  const menu = document.querySelector('.case-menu:not(.mc-menu)');
  if (!menu) return;
  const links = [...menu.querySelectorAll('a[href^="#"]')];
  const alvos = links.map((a) => document.querySelector(a.getAttribute('href')));
  let espera = false;
  const marcar = () => {
    espera = false;
    const fim = innerHeight + scrollY >= document.documentElement.scrollHeight - 4;
    let atual = -1;
    alvos.forEach((s, i) => { if (s && s.getBoundingClientRect().top < innerHeight * .34) atual = i; });
    if (fim) atual = alvos.length - 1;
    links.forEach((a, i) => { if (i === atual) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
  };
  addEventListener('scroll', () => { if (!espera) { espera = true; requestAnimationFrame(marcar); } }, { passive: true });
  marcar();
})();

/* Chamada do próximo estudo: a figura passa ao depois quando aparece na tela */
{
  const chamada = document.querySelector('.proximo .painel');
  if (chamada) new IntersectionObserver(([e], olho) => { if (e.isIntersecting) { olho.disconnect(); setTimeout(() => chamada.classList.add('dep'), 700); } }, { threshold: .6 }).observe(chamada);
}

/* Passagem entre páginas: a figura clicada (no cartão ou na chamada do próximo) vira a figura de abertura do estudo */
(() => {
  const limpa = (u) => new URL(u, location.href).pathname.replace(/index\.html$/, '');
  const figura = (u) => {
    if (!u) return null;
    const link = [...document.querySelectorAll('.est h3 a, .proximo h2 a')].find((a) => limpa(a.href) === limpa(u));
    const cartao = link?.closest('.est, .proximo');
    return cartao?.querySelector('[data-passagem]') || cartao?.querySelector('.painel');
  };
  const nomear = (alvo, passagem) => {
    if (!alvo || !passagem) return;
    const abertura = document.querySelector('.abre-fig .painel, .mc-cem');   // só uma figura por vez pode ter o nome
    if (abertura) abertura.style.viewTransitionName = 'none';
    alvo.style.viewTransitionName = 'figura';
    passagem.ready?.catch(() => {});
    passagem.finished.catch(() => {}).finally(() => { alvo.style.viewTransitionName = ''; if (abertura) abertura.style.viewTransitionName = ''; });
  };
  addEventListener('pageswap', (e) => nomear(figura(e.activation?.entry?.url), e.viewTransition));
  addEventListener('pagereveal', (e) => { if (document.querySelector('.grade')) nomear(figura(window.navigation?.activation?.from?.url), e.viewTransition); });
})();

/* Contato no rodapé dos estudos: o número só entra no link quando a página roda, como na página inicial */
for (const link of document.querySelectorAll('[data-whatsapp]')) {
  link.href = `https://wa.me/${link.dataset.whatsapp}?text=${encodeURIComponent('Olá, Fabrício! Vi seu portfólio e gostaria de conversar.')}`;
  link.target = '_blank';
}

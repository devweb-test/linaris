/* Local icons, progressive motion and the original native background player. */
(() => {
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const iconData = JSON.parse(document.getElementById('redesign-icon-data')?.textContent || '{}');
  const parser = new DOMParser();
  function upgradeIcons(scope) {
    if (scope.nodeType !== 1 && scope !== document) return;
    Object.entries(iconData.selectors || {}).forEach(([selector, name]) => {
      const nodes = [...scope.querySelectorAll(selector)];
      if (scope.matches?.(selector)) nodes.unshift(scope);
      nodes.forEach(old => {
        if (old.classList.contains('rd-icon')) return;
        const fresh = document.importNode(parser.parseFromString(iconData.icons[name], 'image/svg+xml').documentElement, true);
        [...old.classList].forEach(token => fresh.classList.add(token));
        old.replaceWith(fresh);
      });
    });
  }
  function prepareVideo(video) {
    video.muted = true;
    video.loop = true;
    video.autoplay = true;
    video.playsInline = true;
    video.setAttribute('muted', '');
    video.setAttribute('playsinline', '');
    const play = () => video.play().catch(() => {});
    if (!video.dataset.redesignPrepared) {
      video.dataset.redesignPrepared = '1';
      video.addEventListener('loadeddata', play);
    }
    play();
  }
  function initVideo() {
    const hero = document.querySelector('.rd-hero');
    if (!hero) return;
    hero.querySelectorAll('video').forEach(prepareVideo);
    if (!hero.dataset.redesignVideoReady) {
      hero.dataset.redesignVideoReady = '1';
      new MutationObserver(records => records.forEach(record => record.addedNodes.forEach(node => {
        if (node.nodeType !== 1) return;
        if (node.tagName === 'VIDEO') prepareVideo(node);
        node.querySelectorAll?.('video').forEach(prepareVideo);
      }))).observe(hero, {childList:true, subtree:true});
    }
    setTimeout(() => hero.querySelectorAll('video').forEach(prepareVideo), 600);
  }
  function motion() {
    if (reducedMotion.matches || !Element.prototype.animate) return;
    document.querySelectorAll('.rd-hero-title, .rd-hero-phones, .rd-hero-selector').forEach((node, i) => {
      node.animate([{opacity:0,transform:'translateY(14px)'},{opacity:1,transform:'translateY(0)'}], {duration:750,delay:i*70,easing:'cubic-bezier(.22,.7,.25,1)'});
    });
    const cards = [...document.querySelectorAll('.rd-category-card, .rd-catalog-card, .rd-advantage, .rd-service-card, .rd-extra-card, .rd-story, .rd-benefits')];
    const observer = new IntersectionObserver(entries => entries.forEach(entry => {
      if (!entry.isIntersecting) return;
      const node = entry.target;
      const delay = cards.indexOf(node)%3*45;
      node.animate([{opacity:0,transform:'translateY(16px)'},{opacity:1,transform:'translateY(0)'}], {duration:650,delay,easing:'cubic-bezier(.22,.7,.25,1)'});
      observer.unobserve(node);
    }), {threshold:0.08});
    cards.forEach(node => observer.observe(node));
  }
  upgradeIcons(document);
  new MutationObserver(records => records.forEach(record => record.addedNodes.forEach(upgradeIcons))).observe(document.body,{childList:true,subtree:true});
  motion();
  window.addEventListener('DOMContentLiteSpeedLoaded', () => {upgradeIcons(document);initVideo();});
  window.addEventListener('load', () => setTimeout(initVideo, 1000));
})();

/* Preserve the native background player, including autoplay on small screens. */
(() => {
  function prepareVideo(video) {
    video.muted = true;
    video.loop = true;
    video.autoplay = true;
    video.playsInline = true;
    video.setAttribute('muted', '');
    video.setAttribute('playsinline', '');
    video.play().catch(() => {});
  }
  function init() {
    const hero = document.querySelector('.rd-hero');
    if (!hero || hero.dataset.redesignVideoReady) return;
    hero.dataset.redesignVideoReady = '1';
    hero.querySelectorAll('video').forEach(prepareVideo);
    new MutationObserver(records => records.forEach(record => record.addedNodes.forEach(node => {
      if (node.nodeType !== 1) return;
      if (node.tagName === 'VIDEO') prepareVideo(node);
      node.querySelectorAll?.('video').forEach(prepareVideo);
    }))).observe(hero, {childList:true, subtree:true});
    // The source pauses mobile playback after initialization; resume the same player.
    setTimeout(() => hero.querySelectorAll('video').forEach(prepareVideo), 600);
  }
  window.addEventListener('DOMContentLiteSpeedLoaded', init);
  window.addEventListener('load', () => setTimeout(init, 1500));
})();

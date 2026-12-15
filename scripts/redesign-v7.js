/* Keep the selector's actual midpoint on the hero edge, including mode changes. */
(() => {
  const filters = document.querySelector('.rd-filters');
  if (!filters) return;
  const promotions = document.querySelector('.rd-promotions');
  const promoPosition = document.getElementById('rd-promotion-position');
  const heroContent = document.querySelector('.rd-hero > .e-con-inner');
  const twoColumns = matchMedia('(min-width:768px)');
  const placePromotions = () => {
    if (!promotions || !promoPosition || !heroContent) return;
    if (twoColumns.matches) heroContent.append(promotions);
    else promoPosition.after(promotions);
  };
  placePromotions();
  twoColumns.addEventListener('change', placePromotions);
  let lastHalf = 0;
  const align = () => {
    const half = Math.round(filters.getBoundingClientRect().height * 50) / 100;
    if (Math.abs(half - lastHalf) < .02) return;
    lastHalf = half;
    document.body.style.setProperty('--rd-filter-half', `${half}px`);
  };
  align();
  if ('ResizeObserver' in window) new ResizeObserver(align).observe(filters);
  else window.addEventListener('resize', align, {passive:true});
  document.fonts?.ready.then(align);
  window.addEventListener('load', align, {once:true});
})();

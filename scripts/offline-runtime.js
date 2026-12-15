(() => {
  let ready = false;
  function notice(text) {
    let box = document.getElementById('offline-notice');
    if (!box) {
      box = document.createElement('dialog'); box.id = 'offline-notice';
      box.style.cssText = 'max-width:440px;padding:28px;border:1px solid #ddd;border-radius:10px;font:16px/1.5 Roboto,sans-serif;color:#222';
      document.body.append(box);
    }
    box.replaceChildren();
    const message = document.createElement('p'); message.textContent = text;
    const close = document.createElement('button'); close.textContent = 'Понятно';
    close.style.cssText = 'border:0;border-radius:4px;padding:10px 24px;background:#da4900;color:#fff;cursor:pointer';
    close.onclick = () => box.close(); box.append(message, close); box.showModal(); close.focus();
  }
  document.addEventListener('submit', event => {
    event.preventDefault(); event.stopImmediatePropagation();
    if (!event.target.reportValidity()) return;
    notice('Это локальная копия главной страницы. Поиск по каталогу, вход в аккаунт и отправка данных доступны на linaris.ru. Данные не отправлены.');
  }, true);
  document.addEventListener('click', event => {
    const chat = event.target.closest('a[onclick*="jivo"], [onclick*="jivo_api"], [data-offline-chat]');
    if (chat) {event.preventDefault(); event.stopImmediatePropagation(); notice('Чат доступен на linaris.ru при подключении к интернету. Телефон поддержки: 8 (831) 262-12-62.');}
  }, true);
  document.addEventListener('change', event => {
    const select = event.target.closest('#linaris_tiers_spec_form select, #linaris_rims_spec_form select, form[name="linaris_tiers_form"] select, form[name="linaris_rims_form"] select');
    if (select && select.value !== 'default') {
      event.stopImmediatePropagation();
      notice('Варианты для следующего поля и результаты подбора загружаются из каталога linaris.ru. Для подбора шин и дисков откройте оригинальный сайт.');
    }
  }, true);
  function init() {
    if (ready) return; ready = true;
    const accept = document.querySelector('#cookie-notice-accept');
    accept?.addEventListener('click', () => {
      const box = document.querySelector('#cookie-notice'); box?.classList.remove('show'); if (box) box.style.display='none';
      try { localStorage.setItem('linaris-cookie-accepted', '1'); } catch {}
    });
    try { if (localStorage.getItem('linaris-cookie-accepted')) document.querySelector('#cookie-notice')?.remove(); } catch {}
    document.addEventListener('click', event => {
      const tab = event.target.closest('.wplb_login_in_modal .tab[data-form]');
      if (tab) {
        document.querySelectorAll('.wplb_login_in_modal form').forEach(form => form.style.display = form.classList.contains(tab.dataset.form) ? '' : 'none');
      }
    });
    // Keep filters and their mode switches native; report the server boundary on results.
    document.addEventListener('click', e => {
      const button = e.target.closest('.wplb_login_in_modal button, .wplb_login_in_modal input[type="submit"]');
      if (button && button.type !== 'submit') {e.preventDefault(); notice('Авторизация доступна на linaris.ru. В локальной копии данные не отправляются.');}
    });
  }
  window.addEventListener('DOMContentLiteSpeedLoaded', init);
  window.addEventListener('load', () => {
    if (typeof window.litespeed_load_delayed_js_force === 'function') window.litespeed_load_delayed_js_force();
    setTimeout(init, 2000);
  });
})();

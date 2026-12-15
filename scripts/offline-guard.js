/* Prevent server requests from the archived client scripts. */
(() => {
  window.ym = window.ym || function () {};
  window._paq = [];
  window.fetch = () => Promise.reject(new Error('Сетевая функция недоступна в локальной копии.'));
  const xhrOpen = XMLHttpRequest.prototype.open;
  XMLHttpRequest.prototype.open = function (method, url, ...rest) {
    const parsed = new URL(url, location.href);
    this.offlineBlocked = /wp-admin|wp-json|wc-ajax|analytics|metrika/.test(parsed.href);
    if (!this.offlineBlocked) return xhrOpen.call(this, method, url, ...rest);
  };
  const xhrSend = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.send = function (...args) {
    if (!this.offlineBlocked) return xhrSend.apply(this, args);
    this.dispatchEvent(new Event('error'));
    this.dispatchEvent(new Event('loadend'));
  };
})();

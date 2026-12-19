/* Anonymous step counter. No cookies, nothing stored on the device, no personal details.
   The visit id is random and only lives while the page is open. */
(function () {
  var kind = location.pathname.replace(/\//g, '');
  if (['love', 'purpose', 'shadow', 'reading'].indexOf(kind) < 0) { window.funnel = function () {}; window.funnelTag = function () { return ''; }; return; }
  var q = new URLSearchParams(location.search);
  var fv = q.get('fv') || '';
  var id = /^[a-f0-9]{24}$/.test(fv) ? fv : Array.prototype.map.call(crypto.getRandomValues(new Uint8Array(12)), function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
  var device = Math.min(screen.width, screen.height) < 600 ? 'phone' : 'computer';
  var source = q.get('utm_source') || '';
  if (!source && document.referrer) { try { source = new URL(document.referrer).hostname.replace(/^(www|l|lm|m)\./, ''); } catch (e) {} }
  var sent = {};

  window.funnel = function (step) {
    if (sent[step]) return;
    if (step === 'form_error' && sent.submit) return;
    sent[step] = 1;
    try {
      var body = JSON.stringify({ v: id, k: kind, s: step, d: device, r: source });
      if (!(navigator.sendBeacon && navigator.sendBeacon('/t', body))) fetch('/t', { method: 'POST', body: body, keepalive: true });
    } catch (e) {}
  };
  window.funnelTag = function () { return [id, device, source].join('|'); };

  /* counts only when the element stays in the middle of the screen for a second, so jumping past does not count */
  function seen(el, step) {
    if (!el || !window.IntersectionObserver) return;
    var timer;
    new IntersectionObserver(function (es) {
      clearTimeout(timer);
      if (es[es.length - 1].isIntersecting) timer = setTimeout(function () { funnel(step); }, 1000);
    }, { rootMargin: '-25% 0px -25% 0px' }).observe(el);
  }
  window.funnelSeen = seen;

  /* runs after the page's own onload, which is what restores a saved preview */
  window.addEventListener('load', function () { setTimeout(function () {
    if (q.get('cancelled')) { funnel('cancelled'); return; }
    if (document.getElementById('landingPage').style.display === 'none') { funnel('returned'); return; }
    funnel('visit');
    seen(document.querySelector('.example-section'), 'example');
    seen(document.querySelector('.inside-section'), 'inside');
    seen(document.querySelector('.value-section'), 'price');
    seen(document.querySelector('.faq-section'), 'faq');
    var form = document.getElementById('formShell');
    seen(form, 'form_view');
    form.addEventListener('input', function () { funnel('form_view'); funnel('form_start'); });
  }, 0); });
})();

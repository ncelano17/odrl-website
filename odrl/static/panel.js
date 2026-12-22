// Slides a driver's or team's page in over the current one. Without it, or in a new tab, the links open the page itself.
(function () {
  if (!window.HTMLDialogElement || !HTMLDialogElement.prototype.showModal) return;
  var panel = document.createElement('dialog'), bar = document.createElement('div'), full = document.createElement('a');
  var close = document.createElement('button'), body = document.createElement('div'), pages = {}, current = '';
  panel.className = 'panel';
  bar.className = 'panelbar';
  full.textContent = 'Open full page';
  close.type = 'button';
  close.textContent = 'Close';
  bar.append(full, close);
  panel.append(bar, body);
  document.body.append(panel);

  function load(url) {
    if (!pages[url]) {
      pages[url] = fetch(url).then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.text();
      }).then(function (text) {
        var page = new DOMParser().parseFromString(text, 'text/html');
        return [page.querySelector('.hero'), page.querySelector('main')];
      });
    }
    return pages[url];
  }
  function open(url) {
    current = url;
    full.href = url;
    panel.setAttribute('aria-label', 'Loading');
    body.innerHTML = '<p class="wrap loading" role="status">Loading</p>';
    panel.classList.remove('leaving');
    if (!panel.open) {
      document.body.style.paddingRight = innerWidth - document.documentElement.clientWidth + 'px';  // no jump when the scrollbar goes
      panel.showModal();
    }
    close.focus();
    load(url).then(function (parts) {
      if (current !== url) return;
      body.replaceChildren.apply(body, parts.map(function (e) { return document.importNode(e, true); }));
      panel.setAttribute('aria-label', body.querySelector('h1').textContent);
      panel.scrollTop = 0;
    }).catch(function () { if (current === url) location.href = url; });
  }
  function leave() {
    if (!panel.open) return;
    current = '';
    panel.classList.add('leaving');
    Promise.all(panel.getAnimations().map(function (a) { return a.finished; })).catch(function () {}).then(function () {
      if (panel.classList.contains('leaving')) panel.close();
    });
  }
  // Back steps through what was opened and then closes the panel, so every other way of closing it goes all the way back
  function back() { if (history.state && history.state.panel) history.go(-history.state.depth); else leave(); }

  panel.addEventListener('close', function () { document.body.style.paddingRight = ''; });

  document.addEventListener('click', function (e) {
    var a = e.target.closest('a');
    if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (a === full || a.origin !== location.origin || !/\/(drivers|teams)\/[^/]+\/$/.test(a.pathname) || a.pathname === location.pathname) return;
    e.preventDefault();
    var depth = panel.open && history.state ? history.state.depth + 1 : 1;
    history.pushState({ panel: a.href, depth: depth }, '');
    open(a.href);
  });
  close.addEventListener('click', back);
  panel.addEventListener('cancel', function (e) { e.preventDefault(); back(); });
  panel.addEventListener('click', function (e) { if (e.target === panel && e.clientX < panel.getBoundingClientRect().left) back(); });
  addEventListener('popstate', function () {
    if (history.state && history.state.panel) open(history.state.panel); else leave();
  });
  if (history.state && history.state.panel) open(history.state.panel);
})();

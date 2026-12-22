// Shows the all-time wins or the Champions Hall, one at a time, and the top of the wins list first. Without it, everything shows.
(function () {
  var TOP = 25, pick = document.querySelector('.pick'), buttons = Array.from(pick.querySelectorAll('button'));
  var views = Array.from(document.querySelectorAll('#history > section'));
  function show() {
    var key = location.hash === '#champions' ? 'champions' : '';
    buttons.forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.show === key); });
    views.forEach(function (v) { v.hidden = v.dataset.view !== (key || 'wins'); });
  }
  buttons.forEach(function (b) {
    b.addEventListener('click', function () {
      history.replaceState(null, '', b.dataset.show ? '#' + b.dataset.show : location.pathname);
      show();
    });
  });
  addEventListener('hashchange', show);
  // the buttons already name each view
  views.forEach(function (v) { v.querySelector('h2').className = 'vh'; });
  pick.hidden = false;
  show();

  var more = document.querySelector('.more'), rows = Array.from(document.querySelectorAll('.wins tbody tr'));
  function cut(all) {
    rows.forEach(function (r, i) { r.hidden = !all && i >= TOP; });
    more.setAttribute('aria-expanded', all);
    more.textContent = all ? 'Show the top ' + TOP : 'Show all ' + rows.length + ' drivers';
  }
  if (rows.length > TOP) {
    more.hidden = false;
    cut(false);
    more.addEventListener('click', function () {
      var all = more.getAttribute('aria-expanded') !== 'true';
      cut(all);
      if (!all) more.scrollIntoView({ block: 'center' });
    });
  }
})();

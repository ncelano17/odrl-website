// Shows one [data-view] section at a time, picked with the .pick buttons and kept in the address (#name). Without it, everything shows.
(function () {
  var pick = document.querySelector('.pick'), buttons = Array.from(pick.querySelectorAll('button'));
  var views = Array.from(document.querySelectorAll('[data-view]')), names = views.map(function (v) { return v.dataset.view; });
  var page = location.pathname;
  function show() {
    if (location.pathname !== page) return; // a driver or team is open on top of this page
    var at = Math.max(names.indexOf(location.hash.slice(1)), 0);
    buttons.forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.show === names[at]); });
    views.forEach(function (v, i) { v.hidden = i !== at; });
  }
  buttons.forEach(function (b) {
    b.addEventListener('click', function () {
      history.replaceState(null, '', b.dataset.show === names[0] ? page : '#' + b.dataset.show);
      show();
    });
  });
  addEventListener('hashchange', show);
  // the buttons already name each view
  views.forEach(function (v) { v.querySelector('h2').className = 'vh'; });
  pick.hidden = false;
  show();
})();

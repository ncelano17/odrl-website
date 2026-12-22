// Filters the schedule by series, and keeps the choice in the address so it can be shared. Without it, every race shows.
(function () {
  var pick = document.querySelector('.pick'), buttons = Array.from(pick.querySelectorAll('button'));
  var sections = Array.from(document.querySelectorAll('#schedule > section'));
  sections.forEach(function (s) { s.none = s.querySelector('.none'); s.words = s.none.textContent; });
  function show() {
    var key = location.hash.slice(1), on = buttons.find(function (b) { return b.dataset.show === key; }) || buttons[0];
    key = on.dataset.show;
    buttons.forEach(function (b) { b.setAttribute('aria-pressed', b === on); });
    sections.forEach(function (s) {
      var any = false;
      s.querySelectorAll('.month').forEach(function (m) {
        var some = false;
        m.querySelectorAll('.race').forEach(function (r) {
          r.hidden = key !== '' && r.dataset.series !== key;
          if (!r.hidden) some = any = true;
        });
        m.hidden = !some;
      });
      s.none.hidden = any;
      s.none.textContent = key ? s.words.replace('races', on.textContent + ' races') : s.words;
    });
  }
  buttons.forEach(function (b) {
    b.addEventListener('click', function () {
      history.replaceState(null, '', b.dataset.show ? '#' + b.dataset.show : location.pathname);
      show();
    });
  });
  addEventListener('hashchange', show);
  pick.hidden = false;
  show();
})();

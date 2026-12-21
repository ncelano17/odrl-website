// Fills in the home page countdowns, once a second. Without it, the dates still show.
(function () {
  var box = document.getElementById('clocks'), HOURS3 = 3 * 3600e3;
  var cards = Array.from(box.children).map(function (el) {
    return { el: el, name: el.dataset.name, races: JSON.parse(el.dataset.races) };
  });
  function set(el, text) { if (el.textContent !== String(text)) el.textContent = text; }
  function tick() {
    var now = Date.now();
    cards.forEach(function (c) {
      var r = c.races.find(function (x) { return Date.parse(x.starts_at) + HOURS3 > now; });
      c.at = r ? Date.parse(r.starts_at) : Infinity;
      set(c.el.querySelector('h2'), r ? r.track : 'No race scheduled');
      set(c.el.querySelector('.when'), r ? r.when : '');
      set(c.el.querySelector('.next'), r && c.at <= now ? c.name + ' is racing now' : r ? 'Next up: ' + c.name : c.name);
      var units = c.el.querySelector('.units');
      units.hidden = !r || c.at <= now;
      if (units.hidden) return;
      var s = Math.floor((c.at - now) / 1000);
      [Math.floor(s / 86400), Math.floor(s / 3600) % 24, Math.floor(s / 60) % 60, s % 60].forEach(function (n, i) {
        set(units.children[i].firstChild, i ? String(n).padStart(2, '0') : n);
      });
    });
    var order = cards.slice().sort(function (a, b) { return a.at === b.at ? 0 : a.at - b.at; });
    if (order.some(function (c, i) { return box.children[i] !== c.el; })) order.forEach(function (c) { box.appendChild(c.el); });
  }
  tick();
  setInterval(tick, 1000);
})();

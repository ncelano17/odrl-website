// Shows the top of the all-time wins list first. Without it, every driver shows.
(function () {
  var TOP = 25;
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

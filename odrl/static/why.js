// Opens and closes the summary under each driver in the power rankings. Without it, every summary shows.
(function () {
  document.querySelectorAll('.hint').forEach(function (h) { h.hidden = false; });
  document.querySelectorAll('.whybtn').forEach(function (b) {
    var row = document.getElementById(b.getAttribute('aria-controls'));
    function show(open) { row.hidden = !open; b.setAttribute('aria-expanded', open); }
    b.hidden = false;
    show(row.hasAttribute('data-open'));
    b.addEventListener('click', function () { show(row.hidden); });
  });
})();

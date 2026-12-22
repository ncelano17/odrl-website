// Adds a search box and sortable headings to the standings. Without it, the table still shows in points order.
document.querySelectorAll('table.sortable').forEach(function (table) {
  var body = table.tBodies[0], rows = Array.from(body.rows), heads = Array.from(table.tHead.rows[0].cells);
  function name(row) { return (row.querySelector('th a') || row.querySelector('th')).textContent.trim(); }
  function value(row, i, numeric) {
    if (heads[i].textContent === 'Driver') return name(row).toLowerCase();
    var cell = row.cells[i], text = (cell.dataset.sort === undefined ? cell.textContent : cell.dataset.sort).trim();
    if (!numeric) return text.toLowerCase();
    if (text === 'Leader') return 0;
    var n = parseFloat(text.replace(/,/g, ''));
    return isNaN(n) ? null : n;
  }
  heads.forEach(function (th, i) {
    var numeric = i < 2 || th.classList.contains('n'), button = document.createElement('button');
    button.type = 'button';
    button.textContent = th.textContent;
    th.replaceChildren(button);
    button.addEventListener('click', function () {
      var now = th.getAttribute('aria-sort'), low = !numeric || i === 0 || button.textContent === 'Behind';
      var up = now ? now === 'descending' : low;
      heads.forEach(function (h) { h.removeAttribute('aria-sort'); });
      th.setAttribute('aria-sort', up ? 'ascending' : 'descending');
      rows.slice().sort(function (a, b) {
        var x = value(a, i, numeric), y = value(b, i, numeric);
        if (x === null || y === null) return (x === null) - (y === null);
        return (x < y ? -1 : x > y ? 1 : 0) * (up ? 1 : -1);
      }).forEach(function (r) { body.appendChild(r); });
    });
  });
  var find = document.createElement('div'), label = document.createElement('label'), input = document.createElement('input'), said = document.createElement('span');
  find.className = 'find';
  label.textContent = table.dataset.find;
  label.htmlFor = input.id = 'find-driver';
  input.type = 'search';
  input.autocomplete = 'off';
  said.setAttribute('role', 'status');
  find.append(label, input, said);
  table.parentNode.before(find);
  input.addEventListener('input', function () {
    var q = input.value.trim().toLowerCase(), shown = 0;
    rows.forEach(function (r) {
      r.hidden = name(r).toLowerCase().indexOf(q) < 0;
      if (!r.hidden) shown++;
    });
    said.textContent = q ? (shown ? shown + ' of ' + rows.length + ' drivers' : 'No driver matches that name.') : '';
  });
});

// Runs the points ticker. Without it, or with reduced motion on, the ticker is a row you scroll by hand.
(function () {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var box = document.getElementById('ticker'), list = box.querySelector('ul'), button = box.querySelector('button');
  var tape = list.parentNode, copies = Math.ceil(tape.clientWidth / list.offsetWidth);
  for (var i = 0; i < copies; i++) {
    var copy = list.cloneNode(true);
    copy.inert = true;
    copy.setAttribute('aria-hidden', 'true');
    tape.appendChild(copy);
  }
  box.style.setProperty('--time', list.offsetWidth / 25 + 's');
  box.classList.add('runs');
  button.hidden = false;
  function hold(on) {
    box.classList.toggle('held', on);
    button.textContent = on ? 'Play' : 'Pause';
    try { localStorage.setItem('ticker', on ? 'held' : ''); } catch (e) { /* private window */ }
  }
  var held = false;
  try { held = localStorage.getItem('ticker') === 'held'; } catch (e) { /* private window */ }
  hold(held);
  button.addEventListener('click', function () { hold(!box.classList.contains('held')); });
})();

/* meetmacao.com — month calendar: type filter and "show all events" per day.
 * Static HTML is fully readable without this script. */
(function () {
  'use strict';
  var grid = document.querySelector('.cal-grid');
  if (!grid) return;
  var filter = document.querySelector('.cal-filter');
  var active = 'all';
  function apply() {
    grid.querySelectorAll('.cal-day').forEach(function (day) {
      var any = false;
      day.querySelectorAll('.cal-ev, .cal-f, .cal-h').forEach(function (el) {
        var c = el.classList.contains('cal-f') ? 'fest' : el.classList.contains('cal-h') ? 'hol' : el.className.replace('cal-ev c-', '').split(' ')[0];
        var show = active === 'all' || c === active || c === 'hol';
        el.hidden = !show; if (show) any = true;
      });
      day.classList.toggle('cal-empty', !any);
    });
  }
  grid.addEventListener('click', function (ev) {
    var b = ev.target.closest('.cal-more');
    if (b) { var day = b.closest('.cal-day'); day.classList.add('cal-open'); b.hidden = true; }
  });
  if (filter) filter.addEventListener('click', function (ev) {
    var b = ev.target.closest('button'); if (!b) return;
    active = b.dataset.c;
    filter.querySelectorAll('button').forEach(function (x) { var on = x === b; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on); });
    apply();
  });
})();

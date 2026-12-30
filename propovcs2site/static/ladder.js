/* /ladder/: the code typed from the map, and the table (the service: ladder/ in the repo).
   Names are always written as text, never as HTML. */
(function () {
  'use strict';
  var form = document.getElementById('ladder'), say = document.getElementById('ladder-say');
  var box = document.getElementById('rungs'), none = box.querySelector('.none'), table = box.querySelector('table');
  var code = form.elements.code, name = form.elements.name, button = form.querySelector('button');
  var T = JSON.parse(document.getElementById('ladder-texts').textContent);
  var api = form.getAttribute('data-api'), lang = form.getAttribute('data-lang');
  var calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var number = function (n) { return Number(n).toLocaleString(lang); };
  var fill = function (text, values) { return text.replace(/\{(\w+)\}/g, function (all, key) { return key in values ? values[key] : all; }); };

  // The code: capitals and dashes by themselves, also when pasted. O is 0; I and L are 1, as in the map.
  function clean(text) { return text.toUpperCase().replace(/O/g, '0').replace(/[IL]/g, '1').replace(/[^0-9A-Z]/g, '').slice(0, 10); }
  function dashed(text) { return [text.slice(0, 4), text.slice(4, 8), text.slice(8)].filter(Boolean).join('-'); }
  code.addEventListener('input', function () {
    var before = clean(code.value.slice(0, code.selectionStart)).length, text = dashed(clean(code.value));
    if (text !== code.value) {
      code.value = text;
      var at = before + (before > 8 ? 2 : before > 4 ? 1 : 0);
      code.setSelectionRange(at, at);
    }
    wrong(code, false);
  });
  name.addEventListener('input', function () { wrong(name, false); });
  code.addEventListener('keydown', function (event) {
    if (event.key === 'Enter' && !name.value.trim()) { event.preventDefault(); name.focus(); }
  });

  function wrong(field, is) { if (is) field.setAttribute('aria-invalid', 'true'); else field.removeAttribute('aria-invalid'); }
  function tell(text, kind) { say.textContent = text; say.className = kind || ''; }
  function ask(path, options) {
    var stop = new AbortController(), late = setTimeout(function () { stop.abort(); }, 12000);
    return fetch(api + path, Object.assign({signal: stop.signal}, options)).then(function (answer) {
      return answer.json();
    }).finally(function () { clearTimeout(late); });
  }

  function cell(row, text, kind) {
    var td = document.createElement('td');
    td.textContent = text; td.className = kind; row.appendChild(td);
    return td;
  }
  function draw(rows, mine) {
    var list = rows.slice();
    // Below the hundredth: shown too, after a gap, so that everyone finds their row.
    if (mine && !rows.some(function (r) { return r.place === mine.place; })) list.push(mine);
    table.tBodies[0].replaceChildren.apply(table.tBodies[0], list.map(function (r) {
      var row = document.createElement('tr'), is = mine && r.place === mine.place;
      if (is) row.id = 'mine';
      if (is && r.place > rows.length + 1) row.className = 'far';
      cell(row, r.place, 'n');
      var who = cell(row, r.name, 'who');
      who.dir = 'auto';
      if (r.verified) {
        var tick = document.createElement('span');
        tick.className = 'tick'; tick.textContent = '✔'; tick.title = T.pro; tick.setAttribute('aria-label', T.pro); who.appendChild(tick);
      }
      var level = cell(row, r.level, 'lv'), ball = document.createElement('i');
      ball.style.setProperty('--ball', Math.max(4, 22 * Math.pow(.86, r.level - 1)).toFixed(1) + 'px'); level.prepend(ball);
      cell(row, number(r.points), 'pt');
      cell(row, new Date(r.date).toLocaleDateString(lang, {day: '2-digit', month: '2-digit', year: '2-digit'}), 'dt');
      return row;
    }));
    table.hidden = !list.length;
    none.hidden = !!list.length;
    if (!list.length) none.textContent = T.empty;
  }

  (api ? ask('/top') : Promise.reject()).then(function (answer) {
    if (!document.getElementById('mine')) draw(answer.rows, null);
  }).catch(function () { if (table.hidden) none.textContent = T.table_down; });

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    var typed = clean(code.value), who = name.value.replace(/\s+/g, ' ').trim(), size = Array.from(who).length;
    wrong(code, false); wrong(name, false);
    if (typed.length !== 10 || /U/.test(typed)) { wrong(code, true); code.focus(); return tell(T.bad_code, 'bad'); }
    if (size < 2 || size > 20) { wrong(name, true); name.focus(); return tell(T.bad_name, 'bad'); }
    button.disabled = true;
    tell(T.sending);
    (api ? ask('/submit', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({code: typed, name: who})})
      : Promise.reject()).then(function (answer) {
      if (answer.error) {
        if (answer.error === 'bad_code' || answer.error === 'used' || answer.error === 'impossible') wrong(code, true);
        if (answer.error === 'bad_name') wrong(name, true);
        return tell(T[answer.error] || T.down, 'bad');
      }
      var values = {place: number(answer.place), level: answer.level, points: number(answer.points)};
      code.value = '';
      if (answer.review) return tell(fill(T.review, values), 'good');
      var best = answer.best;
      tell(best.now ? fill(T.done, values)
        : fill(T.not_best, {place: values.place, level: values.level, points: values.points, best_level: best.level, best_points: number(best.points)}), 'good');
      draw(answer.rows, {place: answer.place, name: answer.name, level: best.level, points: best.points, date: new Date().toISOString()});
      name.blur(); button.blur();
      document.getElementById('mine').scrollIntoView({block: 'center', behavior: calm ? 'auto' : 'smooth'});
    }).catch(function () { tell(T.down, 'bad'); }).finally(function () { button.disabled = false; });
  });
})();

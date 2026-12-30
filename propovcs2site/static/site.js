// propovcs2.com: copy buttons, the mobile menu, the players list filters, the crosshair filter.
(function () {
  var toast = document.getElementById('toast');
  function tell(text) {
    if (!toast) return;
    toast.textContent = (toast.getAttribute('data-copied') || 'Copied') + ': ' + text;
    toast.classList.add('on');
    clearTimeout(tell.timer);
    tell.timer = setTimeout(function () { toast.classList.remove('on'); }, 2600);
  }
  function copy(text) {
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(function () { tell(text); }, function () { fallback(text); });
    } else { fallback(text); }
  }
  function fallback(text) {
    var area = document.createElement('textarea');
    area.value = text; area.setAttribute('readonly', ''); area.style.position = 'fixed'; area.style.opacity = '0';
    document.body.appendChild(area); area.select();
    try { document.execCommand('copy'); tell(text); } catch (e) {}
    document.body.removeChild(area);
  }
  document.addEventListener('click', function (event) {
    var button = event.target.closest('[data-copy]');
    if (button) copy(button.getAttribute('data-copy'));
  });

  // The 24/7 stream: Twitch's player only once asked for (it is heavy).
  document.querySelectorAll('[data-embed]').forEach(function (box) {
    box.addEventListener('click', function () {
      if (box.querySelector('iframe')) return;
      var frame = document.createElement('iframe');
      frame.src = box.getAttribute('data-embed');
      frame.allowFullscreen = true;
      frame.setAttribute('allow', 'autoplay; fullscreen');
      box.appendChild(frame);
    });
  });

  // Google Analytics only once the visitor accepts (its cookies need consent in the EU).
  var consent = document.getElementById('consent');
  function remembered() { try { return localStorage.getItem('consent'); } catch (e) { return null; } }
  function remember(value) { try { localStorage.setItem('consent', value); } catch (e) {} }
  function analytics(id) {
    if (window.gtagLoaded) return;
    window.gtagLoaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', id, { anonymize_ip: true });
    var script = document.createElement('script');
    script.async = true;
    script.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id);
    document.head.appendChild(script);
  }
  if (consent) {
    var id = consent.getAttribute('data-ga');
    var said = remembered();
    if (said === 'yes') analytics(id);
    else if (said !== 'no') consent.hidden = false;
    consent.addEventListener('click', function (event) {
      var button = event.target.closest('[data-consent]');
      if (!button) return;
      var yes = button.getAttribute('data-consent') === 'yes';
      remember(yes ? 'yes' : 'no');
      consent.hidden = true;
      if (yes) analytics(id);
    });
    document.querySelectorAll('[data-consent-reset]').forEach(function (link) {
      link.addEventListener('click', function (event) { event.preventDefault(); consent.hidden = false; });
    });
  }

  // The newest map's notice: once a visit, never again once closed or followed. On a small
  // screen it waits for the cookies answer, so the two never cover the page together.
  var promo = document.getElementById('promo');
  if (promo) {
    var which = promo.getAttribute('data-promo'), gone = false;
    var seen = function (box) { try { return window[box].getItem('promo') === which; } catch (e) { return false; } };
    var mark = function (box) { try { window[box].setItem('promo', which); } catch (e) {} };
    var offer = function () {
      if (gone || (consent && !consent.hidden && window.innerWidth < 920)) return;
      promo.hidden = false;
      mark('sessionStorage');
    };
    var dismiss = function () { gone = true; promo.hidden = true; mark('localStorage'); };
    if (!seen('localStorage') && !seen('sessionStorage')) {
      setTimeout(offer, 1200);
      if (consent) consent.addEventListener('click', function () { setTimeout(offer, 500); });
    }
    promo.addEventListener('click', function (event) { if (event.target.closest('[data-promo-close], a')) dismiss(); });
    document.addEventListener('keydown', function (event) { if (event.key === 'Escape' && !promo.hidden) dismiss(); });
  }

  // A map's clip plays while it is on the screen (not for who asked for less motion).
  var clips = document.querySelectorAll('[data-clip]');
  if (clips.length && window.IntersectionObserver && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    var watcher = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { var playing = entry.target.play(); if (playing) playing.catch(function () {}); }
        else entry.target.pause();
      });
    }, {threshold: .4});
    clips.forEach(function (clip) { watcher.observe(clip); });
  }

  // Two maps from the same camera: drag to compare. The first time it is seen the line
  // moves by itself, so it is plain that it can be dragged.
  document.querySelectorAll('[data-compare]').forEach(function (box) {
    var range = box.querySelector('input'), turn = 0, once;
    var calm = !window.IntersectionObserver || matchMedia('(prefers-reduced-motion: reduce)').matches;
    var put = function (value) { range.value = value; box.style.setProperty('--p', value); };
    var stop = function () { turn++; if (once) once.disconnect(); };
    var glide = function (wait, ms, at) {
      var mine = ++turn, start = performance.now() + wait;
      requestAnimationFrame(function step(now) {
        if (mine !== turn) return;
        var part = Math.max(0, Math.min((now - start) / ms, 1));
        put(at(part));
        if (part < 1) requestAnimationFrame(step);
      });
    };
    range.addEventListener('pointerdown', stop);
    range.addEventListener('input', function () { stop(); put(range.value); });
    if (!calm) {
      once = new IntersectionObserver(function (entries) {
        if (!entries[0].isIntersecting) return;
        stop();
        glide(0, 2600, function (part) { return 50 + 32 * Math.sin(part * 2 * Math.PI) * (1 - part * .3); });
      }, {threshold: .6});
      once.observe(box);
    }
    // Chosen in the menu of maps: the line moves over to show that one.
    document.querySelectorAll('.maps [data-side]').forEach(function (link) {
      var show = function () {
        var from = +range.value, side = +link.getAttribute('data-side');
        stop();
        if (calm) put(side);
        else glide(500, 900, function (part) { return from + (side - from) * part * part * (3 - 2 * part); });
      };
      link.addEventListener('click', show);
      if (location.hash === link.hash) show();
    });
  });

  // The way back to the menu of maps, while the menu is out of sight.
  var maps = document.querySelector('.maps'), tomaps = document.querySelector('.tomaps');
  if (maps && tomaps && window.IntersectionObserver) {
    new IntersectionObserver(function (entries) {
      tomaps.hidden = entries[entries.length - 1].isIntersecting;
    }).observe(maps);
  }

  // The mobile menu.
  document.querySelectorAll('[data-menu]').forEach(function (button) {
    button.addEventListener('click', function () { button.closest('.top').classList.toggle('open'); });
  });

  // The crosshairs page: filter by style.
  document.querySelectorAll('[data-filter]').forEach(function (bar) {
    var cards = document.querySelectorAll(bar.getAttribute('data-filter'));
    bar.addEventListener('click', function (event) {
      var button = event.target.closest('button');
      if (!button) return;
      bar.querySelectorAll('button').forEach(function (b) { b.classList.toggle('on', b === button); });
      var value = button.getAttribute('data-value');
      cards.forEach(function (card) { card.hidden = value !== '' && card.getAttribute('data-style') !== value; });
    });
  });

  // The players list: search, team, country, "with POVs", sort. Rows carry
  // data-name, data-team, data-country, data-povs and data-last.
  var list = document.querySelector('[data-players]');
  if (list) {
    var grid = list.querySelector('.teams');
    var cards = Array.prototype.slice.call(list.querySelectorAll('.tcard'));
    var rows = Array.prototype.slice.call(list.querySelectorAll('.row'));
    rows.forEach(function (row) { row._card = row.parentNode; });  // its team, to go back to
    var search = list.querySelector('[data-q]'), team = list.querySelector('[data-team-pick]');
    var country = list.querySelector('[data-country-pick]'), withPov = list.querySelector('[data-with-pov]');
    var count = list.querySelector('[data-count]'), none = list.querySelector('[data-none]');
    var sort = 'team';
    var params = new URLSearchParams(location.search);
    if (params.get('team') && team) team.value = params.get('team');
    if (params.get('q') && search) search.value = params.get('q');
    function apply() {
      var words = (search && search.value || '').trim().toLowerCase();
      var shown = 0;
      rows.forEach(function (row) {
        var ok = (!words || (row.getAttribute('data-name') + ' ' + row.getAttribute('data-team') + ' '
                   + row.getAttribute('data-country-name')).toLowerCase().indexOf(words) >= 0)
          && (!team || !team.value || row.getAttribute('data-team') === team.value)
          && (!country || !country.value || row.getAttribute('data-country') === country.value)
          && (!withPov || !withPov.checked || row.getAttribute('data-povs') !== '0');
        row.hidden = !ok;
        if (ok) shown++;
      });
      if (sort === 'team') {
        grid.classList.remove('flat');
        rows.forEach(function (row) { row._card.appendChild(row); });
        cards.forEach(function (card) { card.hidden = !card.querySelector('.row:not([hidden])'); });
      } else {
        grid.classList.add('flat');
        var key = {player: 'data-name', country: 'data-country-name', povs: 'data-povs', last: 'data-last'}[sort];
        var numeric = sort === 'povs' || sort === 'last';
        var sorted = rows.slice().sort(function (a, b) {
          var x = a.getAttribute(key) || '', y = b.getAttribute(key) || '';
          if (numeric) return parseFloat(y) - parseFloat(x);
          if (!x || !y) return x ? -1 : y ? 1 : 0;  // not known: last
          return x.localeCompare(y, document.documentElement.lang);
        });
        cards.forEach(function (card, i) { card.hidden = i > 0; });
        var first = cards[0];
        sorted.forEach(function (row) { first.appendChild(row); });
        first.hidden = false;
      }
      if (count) count.textContent = shown;
      if (none) none.hidden = shown > 0;
    }
    [search, team, country, withPov].forEach(function (input) {
      if (input) input.addEventListener(input.tagName === 'INPUT' && input.type === 'text' ? 'input' : 'change', apply);
    });
    list.querySelectorAll('[data-sort]').forEach(function (button) {
      button.addEventListener('click', function () {
        sort = button.getAttribute('data-sort');
        list.querySelectorAll('[data-sort]').forEach(function (b) { b.classList.toggle('on', b === button); });
        apply();
      });
    });
    document.querySelectorAll('[data-focus-search]').forEach(function (button) {
      button.addEventListener('click', function (event) { event.preventDefault(); search.focus(); search.scrollIntoView({block: 'center'}); });
    });
    apply();
  }
})();

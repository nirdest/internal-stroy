/* Client-side search for the static site. No external dependencies. */
(function () {
  'use strict';
  var results = document.getElementById('search-results');
  if (!results) return;

  var params = new URLSearchParams(location.search);
  var query = (params.get('s') || '').trim();

  function norm(s) {
    return (s || '').toLowerCase().replace(/ё/g, 'е').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  }

  function termsOf(q) {
    return norm(q).split(/\s+/).filter(function (t) { return t.length > 0; });
  }

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  }

  function highlight(parent, text, terms) {
    if (!terms.length || !text) { parent.textContent = text || ''; return; }
    var re = new RegExp('(' + terms.map(function (t) {
      return t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    }).join('|') + ')', 'gi');
    var last = 0, m;
    while ((m = re.exec(text)) !== null) {
      if (m.index > last) parent.appendChild(document.createTextNode(text.slice(last, m.index)));
      parent.appendChild(el('mark', '', m[0]));
      last = m.index + m[0].length;
      if (m.index === re.lastIndex) re.lastIndex++;
    }
    if (last < text.length) parent.appendChild(document.createTextNode(text.slice(last)));
  }

  function snippet(item, terms) {
    var text = item.text || '';
    var low = norm(text);
    var idx = -1;
    for (var i = 0; i < terms.length; i++) {
      var p = low.indexOf(terms[i]);
      if (p >= 0 && (idx < 0 || p < idx)) idx = p;
    }
    if (idx < 0) return (item.excerpt || text).slice(0, 260);
    var start = Math.max(0, idx - 90);
    var s = text.slice(start, start + 260);
    return (start > 0 ? '…' : '') + s + (start + 260 < text.length ? '…' : '');
  }

  function render(items, terms) {
    results.textContent = '';
    if (!query) {
      results.appendChild(el('p', '', 'Введите запрос в поле поиска.'));
      return;
    }
    if (!items.length) {
      var none = el('p', 'no-results', 'По запросу «' + query + '» ничего не найдено.');
      results.appendChild(none);
      return;
    }
    var count = el('p', 'search-count', 'Найдено результатов: ' + items.length);
    results.appendChild(count);
    items.slice(0, 50).forEach(function (item) {
      var art = el('article', 'search-result');
      var h = el('h2', 'entry-title');
      var a = el('a');
      a.href = '../' + item.url.replace(/^\/+/, '');
      highlight(a, item.title, terms);
      h.appendChild(a);
      art.appendChild(h);
      var meta = el('div', 'entry-meta');
      if (item.date) {
        var d = el('span', 'posted-on', item.date.split('-').reverse().join('.'));
        meta.appendChild(d);
      }
      art.appendChild(meta);
      var p = el('p', 'search-snippet');
      highlight(p, snippet(item, terms), terms);
      art.appendChild(p);
      results.appendChild(art);
    });
    if (items.length > 50) {
      results.appendChild(el('p', 'search-count', 'Показаны первые 50 результатов.'));
    }
  }

  var terms = termsOf(query);
  if (!query) { render([], []); return; }

  fetch('../search-index.json', { credentials: 'same-origin' })
    .then(function (r) { if (!r.ok) throw new Error('search index: ' + r.status); return r.json(); })
    .then(function (data) {
      var scored = [];
      data.forEach(function (item) {
        var hay = norm(item.title + ' ' + item.excerpt + ' ' + item.text);
        if (!terms.every(function (t) { return hay.indexOf(t) >= 0; })) return;
        var title = norm(item.title);
        var score = 0;
        terms.forEach(function (t) {
          if (title.indexOf(t) >= 0) score += 12;
          var n = hay.split(t).length - 1;
          score += Math.min(n, 6);
        });
        scored.push({ item: item, score: score });
      });
      scored.sort(function (a, b) {
        return b.score - a.score || (b.item.date || '').localeCompare(a.item.date || '');
      });
      render(scored.map(function (x) { return x.item; }), terms);
      document.title = 'Поиск: ' + query + ' — Интерьерная Гостиная';
    })
    .catch(function (e) {
      results.textContent = 'Не удалось загрузить поисковый индекс. ' + e.message;
    });
})();

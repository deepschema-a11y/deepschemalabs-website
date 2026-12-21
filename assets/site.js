// Shared behaviour for all pages. Every block checks that its elements exist first.
(function () {
  // Mobile menu
  var menu = document.querySelector('.menu');
  var links = document.querySelector('.links');
  if (menu && links) {
    menu.addEventListener('click', function () {
      var open = links.classList.toggle('open');
      menu.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  // Footer year
  var y = document.getElementById('y');
  if (y) y.textContent = new Date().getFullYear();

  // The Transformer: before-and-after demo
  var demo = document.getElementById('tx-demo');
  if (demo) {
    var rows = demo.querySelectorAll('tbody tr');
    var status = demo.querySelector('[data-status]');
    var go = demo.querySelector('[data-transform]');
    var reset = function () {
      rows.forEach(function (r) { r.hidden = true; r.classList.remove('in'); });
      status.textContent = 'Pick a supplier file, then select Transform.';
    };
    demo.querySelectorAll('input[name="tx-src"]').forEach(function (i) {
      i.addEventListener('change', function () {
        demo.querySelectorAll('.tx-file').forEach(function (f) {
          f.classList.toggle('on', i.value === 'both' || f.dataset.src === i.value);
        });
        reset();
      });
    });
    go.addEventListener('click', function () {
      var src = demo.querySelector('input[name="tx-src"]:checked').value;
      var n = 0;
      rows.forEach(function (r) {
        var show = src === 'both' || r.dataset.src === src;
        r.hidden = !show;
        if (show) { (function (row, d) { setTimeout(function () { row.classList.add('in'); }, d); })(r, n * 140); n++; }
      });
      status.textContent = n + ' rows in the standard format.' + (src === 'b' ? ' Pipes became columns, ISO dates were reformatted and codes translated.' : ' Title lines, the blank line and the footer were left out, and brackets became minus signs.');
    });
    demo.classList.add('ready');
    reset();
  }

  // Pause buttons for looping hero animations
  document.querySelectorAll('[data-pause]').forEach(function (b) {
    var target = document.getElementById(b.getAttribute('data-pause'));
    b.addEventListener('click', function () {
      var paused = target.classList.toggle('paused');
      b.setAttribute('aria-pressed', paused ? 'true' : 'false');
      b.textContent = paused ? 'Play animation' : 'Pause animation';
    });
  });

  // Launch Readiness Audit: score calculator (same rules as the product)
  var calc = document.getElementById('lra-calc');
  if (calc) {
    var outs = calc.querySelectorAll('output');
    var arc = calc.querySelector('[data-arc]');
    var C = 2 * Math.PI * 76;
    var update = function () {
      var n = {}, score = 100;
      outs.forEach(function (o) { n[o.id] = +o.value || 0; score -= n[o.id] * +o.dataset.w; });
      score = Math.max(0, score);
      if (n['n-c'] > 0) score = Math.min(score, 49);
      else if (n['n-h'] > 0) score = Math.min(score, 84);
      var label = score >= 85 ? 'Ready' : score >= 50 ? 'Ready after fixes' : 'Not ready';
      var col = score >= 85 ? '#86EFAC' : score >= 50 ? '#FDE68A' : '#FCA5A5';
      calc.querySelector('[data-score]').textContent = score;
      var l = calc.querySelector('[data-label]');
      l.textContent = label; l.style.color = col;
      l.style.background = 'color-mix(in srgb,' + col + ' 15%,transparent)';
      arc.style.stroke = col;
      arc.style.strokeDashoffset = C * (1 - score / 100);
    };
    calc.querySelectorAll('button[data-for]').forEach(function (b) {
      b.addEventListener('click', function () {
        var o = document.getElementById(b.dataset.for);
        o.value = Math.max(0, Math.min(20, (+o.value || 0) + +b.dataset.d));
        update();
      });
    });
    arc.style.transition = 'stroke-dashoffset .4s, stroke .4s';
    update();
  }

  // Copy buttons
  document.querySelectorAll('[data-copy]').forEach(function (b) {
    b.addEventListener('click', function () {
      var src = document.getElementById(b.getAttribute('data-copy'));
      if (!navigator.clipboard) return;
      navigator.clipboard.writeText(src.textContent.trim()).then(function () {
        var t = b.textContent; b.textContent = 'Copied'; setTimeout(function () { b.textContent = t; }, 1600);
      });
    });
  });
})();

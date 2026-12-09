/* 태그로 들어올 때마다 화면 위에 검은 자리를 무작위로 놓는다.
   필름 입자처럼 불규칙한 덩어리와, 화소처럼 격자에 맞춘 사각형 무리를 섞는다.
   완전한 검정(0,0,0) = 소자가 꺼진 자리. 그 위에 보는 사람이 비친다.
   스크롤하면 검은 자리마다 제 속도로 따라 흘러서, 가려졌던 글이 드러나고 다른 곳이 가려진다.
   누르거나 글을 고르는 데는 방해하지 않는다.
   글이 읽히도록 덮는 면적은 화면의 약 6~9%로 제한한다. */
(function () {
  var NS = "http://www.w3.org/2000/svg";
  var W = window.innerWidth, H = Math.max(window.innerHeight, screen.height || 0);
  var svg = document.createElementNS(NS, "svg");
  svg.setAttribute("class", "voids");
  svg.setAttribute("viewBox", "0 0 " + W + " " + H);
  svg.setAttribute("preserveAspectRatio", "xMidYMin slice");
  svg.setAttribute("aria-hidden", "true");
  function rnd(a, b) { return a + Math.random() * (b - a); }
  var layers = [], cur = null;
  // 덩어리 하나 = 층 하나. 층마다 스크롤 속도가 다르다. 위아래로 이어 붙여 화면 밖으로 나가면 반대편에서 다시 들어온다.
  function layer() {
    var wrap = document.createElementNS(NS, "g"), a = document.createElementNS(NS, "g");
    wrap.appendChild(a); svg.appendChild(wrap);
    cur = { wrap: wrap, a: a, k: rnd(0.25, 0.75) * (Math.random() < 0.2 ? -1 : 1) };
    layers.push(cur);
  }
  function add(el) { el.setAttribute("fill", "#000"); cur.a.appendChild(el); }
  var budget = W * H * rnd(0.06, 0.09), used = 0;

  // 필름 입자: 가장자리가 들쭉날쭉한 덩어리. 작은 것 여럿, 큰 것 몇 개.
  function grain(r) {
    layer();
    var cx = rnd(0, W), cy = rnd(0, H), k = 9 + Math.floor(Math.random() * 8), pts = [];
    for (var i = 0; i < k; i++) {
      var a = i / k * Math.PI * 2 + rnd(-0.25, 0.25), rr = r * rnd(0.45, 1.15);
      pts.push((cx + Math.cos(a) * rr).toFixed(1) + "," + (cy + Math.sin(a) * rr).toFixed(1));
    }
    var p = document.createElementNS(NS, "polygon");
    p.setAttribute("points", pts.join(" "));
    add(p);
    return Math.PI * r * r * 0.7;
  }
  // 화소: 격자에 맞춘 정사각형이 이웃으로 번져 나간 무리.
  var g = Math.max(6, Math.round(W / 48));
  function pixels(cells) {
    layer();
    var x = Math.floor(rnd(0, W / g)), y = Math.floor(rnd(0, H / g)), seen = {}, n = 0;
    for (var i = 0; i < cells; i++) {
      var key = x + ":" + y;
      if (!seen[key]) {
        seen[key] = 1; n++;
        var r = document.createElementNS(NS, "rect");
        r.setAttribute("x", x * g); r.setAttribute("y", y * g);
        r.setAttribute("width", g + 0.5); r.setAttribute("height", g + 0.5);
        add(r);
      }
      var d = Math.floor(Math.random() * 4);
      x += d === 0 ? 1 : d === 1 ? -1 : 0; y += d === 2 ? 1 : d === 3 ? -1 : 0;
    }
    return n * g * g;
  }

  var big = 1 + Math.floor(Math.random() * 2);
  for (var i = 0; i < big; i++) used += grain(rnd(W * 0.05, W * 0.11));
  var clusters = 2 + Math.floor(Math.random() * 3);
  for (i = 0; i < clusters && used < budget; i++) used += pixels(4 + Math.floor(Math.random() * 14));
  var guard = 0;
  while (used < budget && guard++ < 400) used += grain(rnd(1.5, W * 0.025));
  for (i = 0; i < layers.length; i++) {
    var b = layers[i].a.cloneNode(true);
    b.setAttribute("transform", "translate(0," + H + ")");
    layers[i].wrap.appendChild(b);
    var c = layers[i].a.cloneNode(true);
    c.setAttribute("transform", "translate(0," + (-H) + ")");
    layers[i].wrap.appendChild(c);
  }
  document.body.appendChild(svg);

  var ticking = false;
  function move() {
    ticking = false;
    var y = window.scrollY || window.pageYOffset || 0;
    for (var i = 0; i < layers.length; i++) {
      var d = (y * layers[i].k) % H;
      layers[i].wrap.setAttribute("transform", "translate(0," + (-d).toFixed(1) + ")");
    }
  }
  window.addEventListener("scroll", function () {
    if (!ticking) { ticking = true; requestAnimationFrame(move); }
  }, { passive: true });
  move();
})();

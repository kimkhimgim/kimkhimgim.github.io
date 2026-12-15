/*
 * 보는 기기에서 디더링하기
 * 회색조 원본을 이 화면의 실제 화소 수(CSS 폭 × devicePixelRatio)로 그린 뒤
 * Atkinson 디더링으로 화소마다 '켜짐(INK) / 꺼짐(검정)' 두 값만 남긴다.
 * 캔버스 화소 하나 = 화면 소자 하나. 꺼진 소자 자리에는 보는 사람이 비친다.
 */
(function () {
  var INK = [231, 228, 220];
  var OFF = [0, 0, 0];

  function render(c) {
    var img = c._img;
    if (!img) return;
    var dpr = window.devicePixelRatio || 1;
    var w = +c.dataset.w, h = +c.dataset.h;
    var cssW = Math.min(c.parentNode.clientWidth, w);
    var dw = Math.max(1, Math.round(cssW * dpr));
    var dh = Math.max(1, Math.round(dw * h / w));
    if (c._done && c.width === dw && c.height === dh) return;

    c.width = dw;
    c.height = dh;
    c.style.width = dw / dpr + "px";
    c.style.height = dh / dpr + "px";

    var ctx = c.getContext("2d");
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(img, 0, 0, dw, dh);

    var data = ctx.getImageData(0, 0, dw, dh);
    var p = data.data, n = dw * dh, g = new Float32Array(n), i;
    for (i = 0; i < n; i++) {
      g[i] = 0.299 * p[i * 4] + 0.587 * p[i * 4 + 1] + 0.114 * p[i * 4 + 2];
    }
    for (var y = 0; y < dh; y++) {
      for (var x = 0; x < dw; x++) {
        var k = y * dw + x, o = g[k], v = o < 128 ? 0 : 255, e = (o - v) / 8;
        g[k] = v;
        if (x + 1 < dw) g[k + 1] += e;
        if (x + 2 < dw) g[k + 2] += e;
        if (y + 1 < dh) {
          if (x > 0) g[k + dw - 1] += e;
          g[k + dw] += e;
          if (x + 1 < dw) g[k + dw + 1] += e;
        }
        if (y + 2 < dh) g[k + 2 * dw] += e;
      }
    }
    var lit = 0;
    for (i = 0; i < n; i++) {
      var on = g[i] >= 128, col = on ? INK : OFF;
      if (on) lit++;
      p[i * 4] = col[0]; p[i * 4 + 1] = col[1]; p[i * 4 + 2] = col[2]; p[i * 4 + 3] = 255;
    }
    ctx.putImageData(data, 0, 0);
    c._done = true;

    var px = c.parentNode.querySelector("[data-px]");
    if (px) {
      var pct = (lit / n * 100).toFixed(1);
      px.innerHTML =
        '<span class="ko">이 화면의 ' + dw + "×" + dh + " 화소 · 켜진 소자 " + pct + "%</span>" +
        '<span class="en" lang="en">this screen, ' + dw + "×" + dh + " px · " + pct + "% lit</span>";
    }
  }

  function all() {
    var cs = document.querySelectorAll("canvas.dither");
    for (var i = 0; i < cs.length; i++) render(cs[i]);
  }

  // root 안에서 아직 시작하지 않은 캔버스만 그린다 (피드로 붙은 글도 이것으로)
  function load(root) {
    var cs = (root || document).querySelectorAll("canvas.dither");
    for (var i = 0; i < cs.length; i++) {
      (function (c) {
        if (c._started) return;
        c._started = true;
        var im = new Image();
        im.onload = function () { c._img = im; render(c); };
        im.src = c.dataset.src;
      })(cs[i]);
    }
  }
  window.ditherIn = load;

  function init() {
    load(document);
    var t;
    window.addEventListener("resize", function () {
      clearTimeout(t);
      t = setTimeout(all, 150);
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();

/*
 * 글 아래로 이어지는 피드
 * 글 끝 가까이 내려가면 바로 이전 글(data-next)을 불러와 아래에 붙인다.
 * 맨 위 가까이 올라가면 바로 다음(새) 글(data-prev)을 불러와 위에 붙이고,
 * 보던 자리가 밀리지 않게 스크롤을 붙인 높이만큼 내린다.
 * 지금 보고 있는 글에 맞춰 주소와 제목을 바꾸되(replaceState) 기록은 쌓지 않는다.
 * 그래서 뒤로 가기 한 번이면 목록으로, 목록은 보던 자리로 돌아간다.
 */
(function () {
  var main = document.querySelector("main");
  var first = main && main.querySelector("article.post");
  if (!first || !window.fetch || !window.IntersectionObserver || !window.DOMParser) return;

  first.dataset.url = location.href;
  var loading = false;
  var last = first;
  var top = first;
  var loadingTop = false;
  // 위로 붙일 때 브라우저의 자동 보정과 겹치지 않게 직접 보정한다
  document.documentElement.style.overflowAnchor = "none";

  // 불러온 글 안의 상대 주소를 그 글의 주소 기준 절대 주소로 바꾼다
  function absolutize(node, base) {
    var attrs = [["canvas", "data-src"], ["img", "src"], ["a", "href"]];
    attrs.forEach(function (pair) {
      node.querySelectorAll(pair[0] + "[" + pair[1] + "]").forEach(function (el) {
        el.setAttribute(pair[1], new URL(el.getAttribute(pair[1]), base).href);
      });
    });
    // noscript 안의 원본은 피드에서 쓰지 않는다
    node.querySelectorAll("noscript").forEach(function (n) { n.remove(); });
  }

  function fetchArticle(url) {
    return fetch(url).then(function (r) { return r.text(); }).then(function (text) {
      var doc = new DOMParser().parseFromString(text, "text/html");
      var art = doc.querySelector("article.post");
      if (!art) return null;
      absolutize(art, url);
      if (art.dataset.next) art.dataset.next = new URL(art.dataset.next, url).href;
      if (art.dataset.prev) art.dataset.prev = new URL(art.dataset.prev, url).href;
      art = document.importNode(art, true);
      art.dataset.url = url;
      return art;
    });
  }

  function loadNext() {
    var rel = last.dataset.next;
    if (loading || !rel) return;
    loading = true;
    var url = new URL(rel, last.dataset.url).href;
    fetchArticle(url).then(function (art) {
      if (!art) return;
      var sep = document.createElement("hr");
      sep.className = "feed-sep";
      last.after(sep);
      sep.after(art);
      last = art;
      if (window.ditherIn) window.ditherIn(art);
      seen.observe(art);
      near.unobserve(sentinel);
      art.after(sentinel);
      near.observe(sentinel);

  // 맨 위 근처(화면 두 개 반 안)에 닿으면 새 글을 위에 붙인다.
  // 처음 들어왔을 때 바로 불러오지 않도록, 손가락이나 휠을 한 번 움직인 뒤부터 켠다.
  var topSentinel = document.createElement("div");
  topSentinel.className = "feed-sentinel";
  first.before(topSentinel);
  var nearTop = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) loadPrev(); });
  }, { rootMargin: "250% 0px 0px 0px" });
  function arm() {
    ["touchstart", "wheel", "keydown", "scroll"].forEach(function (t) { window.removeEventListener(t, arm); });
    nearTop.observe(topSentinel);
  }
  ["touchstart", "wheel", "keydown", "scroll"].forEach(function (t) { window.addEventListener(t, arm, { passive: true }); });
    }).catch(function () {}).then(function () { loading = false; });
  }

  function loadPrev() {
    var rel = top.dataset.prev;
    if (loadingTop || !rel) return;
    loadingTop = true;
    var url = new URL(rel, top.dataset.url).href;
    fetchArticle(url).then(function (art) {
      if (!art) return;
      var sep = document.createElement("hr");
      sep.className = "feed-sep";
      var root = document.documentElement;
      var h0 = root.scrollHeight, y0 = window.scrollY;
      top.before(art);
      art.after(sep);
      window.scrollTo(0, y0 + (root.scrollHeight - h0));
      top = art;
      if (window.ditherIn) window.ditherIn(art);
      seen.observe(art);
      nearTop.unobserve(topSentinel);
      art.before(topSentinel);
      nearTop.observe(topSentinel);
    }).catch(function () {}).then(function () { loadingTop = false; });
  }

  // 글 끝 근처(화면 두 개 반 앞)에 닿으면 다음 글을 불러온다
  var sentinel = document.createElement("div");
  sentinel.className = "feed-sentinel";
  first.after(sentinel);
  var near = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) loadNext(); });
  }, { rootMargin: "0px 0px 250% 0px" });
  near.observe(sentinel);

  // 맨 위 근처(화면 두 개 반 안)에 닿으면 새 글을 위에 붙인다.
  // 처음 들어왔을 때 바로 불러오지 않도록, 손가락이나 휠을 한 번 움직인 뒤부터 켠다.
  var topSentinel = document.createElement("div");
  topSentinel.className = "feed-sentinel";
  first.before(topSentinel);
  var nearTop = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) loadPrev(); });
  }, { rootMargin: "250% 0px 0px 0px" });
  function arm() {
    ["touchstart", "wheel", "keydown", "scroll"].forEach(function (t) { window.removeEventListener(t, arm); });
    nearTop.observe(topSentinel);
  }
  ["touchstart", "wheel", "keydown", "scroll"].forEach(function (t) { window.addEventListener(t, arm, { passive: true }); });

  // 화면 위쪽 1/3을 지나는 글을 '지금 보는 글'로
  var seen = new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (!e.isIntersecting) return;
      var a = e.target;
      if (a.dataset.url && a.dataset.url !== location.href) {
        history.replaceState(history.state, "", a.dataset.url);
        if (a.dataset.title) document.title = a.dataset.title;
      }
    });
  }, { rootMargin: "-30% 0px -69% 0px" });
  seen.observe(first);
})();

// 목록 버튼: 목록에서 들어왔으면 history.back()으로, 아니면 목록 페이지로 간다.
// 어느 쪽이든 목록이 보던 자리로 돌아가도록 표시를 남긴다(목록 페이지가 읽고 지움).
(function () {
  var b = document.querySelector("a.back");
  if (!b) return;
  b.addEventListener("click", function (e) {
    try { sessionStorage.setItem("sajinsul:back", "1"); } catch (err) {}
    var r = document.referrer;
    if (r && r.indexOf(location.origin) === 0 && !/\/p\//.test(new URL(r).pathname) && history.length > 1) {
      e.preventDefault();
      history.back();
    }
  });
})();

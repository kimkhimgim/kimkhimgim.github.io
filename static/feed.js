/*
 * 글 아래로 이어지는 피드
 * 글 끝 가까이 내려가면 바로 이전 글(data-next)을 불러와 아래에 붙인다.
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

  function loadNext() {
    var rel = last.dataset.next;
    if (loading || !rel) return;
    loading = true;
    var url = new URL(rel, last.dataset.url).href;
    fetch(url).then(function (r) { return r.text(); }).then(function (text) {
      var doc = new DOMParser().parseFromString(text, "text/html");
      var art = doc.querySelector("article.post");
      if (!art) return;
      absolutize(art, url);
      if (art.dataset.next) art.dataset.next = new URL(art.dataset.next, url).href;
      art = document.importNode(art, true);
      art.dataset.url = url;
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
    }).catch(function () {}).then(function () { loading = false; });
  }

  // 글 끝 근처(화면 두 개 반 앞)에 닿으면 다음 글을 불러온다
  var sentinel = document.createElement("div");
  sentinel.className = "feed-sentinel";
  first.after(sentinel);
  var near = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) loadNext(); });
  }, { rootMargin: "0px 0px 250% 0px" });
  near.observe(sentinel);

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

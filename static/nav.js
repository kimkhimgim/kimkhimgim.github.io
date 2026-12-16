/*
 * 목록으로 가는 링크(왼쪽 아래 버튼, 글 끝 「목록」)
 * 목록에서 바로 들어왔으면 history.back()으로, 아니면 목록 페이지로 간다.
 * 어느 쪽이든 목록이 보던 자리로 돌아가도록 표시를 남긴다(목록 페이지가 읽고 지움).
 */
(function () {
  document.querySelectorAll("a.to-list").forEach(function (b) {
    b.addEventListener("click", function (e) {
      try { sessionStorage.setItem("sajinsul:back", "1"); } catch (err) {}
      var r = document.referrer;
      if (r && r.indexOf(location.origin) === 0 && !/\/p\//.test(new URL(r).pathname) && history.length > 1) {
        e.preventDefault();
        history.back();
      }
    });
  });
})();

// 첫 화면 커리큘럼 지도: 원을 누르면 오른쪽 창에 그 일차 요약을 열고, 선수·다음 일차를 강조한다.
(function () {
  function init() {
    var root = document.querySelector(".cmap");
    var dataEl = document.getElementById("cmap-data");
    if (!root || !dataEl || root.dataset.ready) return;
    root.dataset.ready = "1";
    var data = JSON.parse(dataEl.textContent);
    var panel = root.querySelector(".cmap-panel");
    var days = root.querySelectorAll(".cmap-day");

    function esc(s) {
      return String(s).replace(/[&<>"]/g, function (c) {
        return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
      });
    }
    function links(list) {
      if (!list.length) return "<span class='cmap-none'>없음</span>";
      return list.map(function (r) {
        return "<button type='button' class='cmap-chip' data-go='" + r.id + "'>" + esc(r.title) + "</button>";
      }).join(" ");
    }
    function show(id) {
      var d = data[id];
      if (!d) return;
      var near = [id].concat(d.requires.map(function (r) { return r.id; }), d.next.map(function (r) { return r.id; }));
      root.classList.add("has-focus");
      days.forEach(function (el) {
        el.classList.toggle("is-near", near.indexOf(el.dataset.id) >= 0);
        el.classList.toggle("is-active", el.dataset.id === id);
      });
      panel.style.setProperty("--cmap-color", d.color);
      panel.innerHTML =
        "<p class='cmap-module'>" + esc(d.module) + (d.mission ? " · 통합 미션" : "") + "</p>" +
        "<h3>" + esc(d.title) + "</h3>" +
        "<p class='cmap-status'>" + esc(d.status) + "</p>" +
        "<dl><dt>배운 것</dt><dd>" + esc(d.topic) + "</dd>" +
        (d.made ? "<dt>내가 만든 것</dt><dd>" + esc(d.made) + "</dd>" : "") +
        "<dt>먼저 보면 좋은 일차</dt><dd>" + links(d.requires) + "</dd>" +
        "<dt>이어지는 일차</dt><dd>" + links(d.next) + "</dd></dl>" +
        (d.href ? "<a class='md-button md-button--primary' href='" + d.href + "'>노트 읽기 →</a>"
                : "<p class='cmap-none'>아직 노트가 없습니다.</p>");
    }

    days.forEach(function (el) {
      el.addEventListener("click", function (e) { e.preventDefault(); show(el.dataset.id); });
      el.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); show(el.dataset.id); }
      });
    });
    panel.addEventListener("click", function (e) {
      var go = e.target.closest("[data-go]");
      if (go) show(go.dataset.go);
    });
    var wip = Object.keys(data).filter(function (k) { return data[k].status !== "완료" && data[k].href; });
    show(wip.length ? wip[wip.length - 1] : Object.keys(data)[0]);
    root.classList.remove("has-focus");   // 처음에는 흐리게 하지 않고, 원을 누른 뒤부터 이웃만 강조
  }
  if (window.document$) window.document$.subscribe(init); else document.addEventListener("DOMContentLoaded", init);
})();

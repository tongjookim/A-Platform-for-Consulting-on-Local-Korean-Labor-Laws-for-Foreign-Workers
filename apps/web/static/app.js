// 폼 제출 중복 방지 및 로딩 표시 (점진적 향상).
(function () {
  function lock(form) {
    var button = form.querySelector('button[type="submit"]');
    if (!button || button.disabled) {
      return;
    }
    var loading = button.getAttribute("data-loading");
    if (loading) {
      button.dataset.original = button.textContent;
      button.textContent = loading;
    }
    button.disabled = true;
  }

  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!(form instanceof HTMLFormElement)) {
      return;
    }
    if (form.matches("[data-lock]")) {
      lock(form);
    }
  });

  // 뒤로 가기로 돌아왔을 때 버튼 상태를 복구한다.
  window.addEventListener("pageshow", function () {
    document.querySelectorAll('button[data-original]').forEach(function (button) {
      button.textContent = button.dataset.original;
      button.disabled = false;
      delete button.dataset.original;
    });
  });
})();

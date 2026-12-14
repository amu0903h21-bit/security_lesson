document.addEventListener("DOMContentLoaded", () => {
  const atSelect = document.getElementById("at_prefix");
  const courseSelect = document.getElementById("course_code");
  const pwInput = document.getElementById("password_body");
  const pwHint = document.getElementById("password_hint");

  if (!atSelect || !courseSelect || !pwInput) {
    return;
  }

  function updatePasswordForm() {
    const atVal = atSelect.value;
    const courseVal = courseSelect.value;

    if (atVal === "") {
      // 「＠なし（自由入力）」が選ばれた場合は自由記述モードにする
      courseSelect.disabled = true;
      pwInput.placeholder = "自由なパスワードを入力";
      if (pwHint) {
        pwHint.textContent = "自由入力モード：任意のパスワードを入力してください。";
      }
    } else {
      // 「@」が選ばれた場合は @ + (DC/BS/AI) + ***** の形式にする
      courseSelect.disabled = false;
      pwInput.placeholder = "*****";
      if (pwHint) {
        pwHint.textContent = `形式例：@${courseVal}*****`;
      }
    }
  }

  atSelect.addEventListener("change", updatePasswordForm);
  courseSelect.addEventListener("change", updatePasswordForm);
  updatePasswordForm();
});

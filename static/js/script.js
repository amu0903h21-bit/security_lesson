
document.addEventListener("DOMContentLoaded", () => {

    const passwordInputs = document.querySelectorAll(
        'input[type="password"]'
    );

    passwordInputs.forEach((input) => {

        const button = document.createElement("button");

        button.type = "button";
        button.textContent = "パスワードを表示";
        button.style.marginTop = "8px";
        button.style.padding = "8px";
        button.style.fontSize = "12px";

        button.addEventListener("click", () => {

            if (input.type === "password") {
                input.type = "text";
                button.textContent = "パスワードを隠す";
            } else {
                input.type = "password";
                button.textContent = "パスワードを表示";
            }

        });

        input.insertAdjacentElement("afterend", button);

    });

});

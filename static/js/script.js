
document.addEventListener("DOMContentLoaded", () => {

    // ======================================
    // パスワード表示・非表示
    // ======================================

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


    // ======================================
    // 演出3：画面の文字化け
    // ======================================

    const effect = document.body.dataset.demoEffect;

    if (effect === "3") {

        const target = document.querySelector(".form-box");

        if (target) {

            const garbleCharacters = [
                "縺", "繧", "譁", "蜿", "逕",
                "莠", "繝", "譛", "縲", "謨",
                "蟄", "驛", "蜊", "謾", "譫"
            ];

            // 入力欄の値は対象外にする
            const walker = document.createTreeWalker(
                target,
                NodeFilter.SHOW_TEXT
            );

            const textNodes = [];

            while (walker.nextNode()) {

                const node = walker.currentNode;

                if (
                    node.parentElement &&
                    !["SCRIPT", "STYLE"].includes(
                        node.parentElement.tagName
                    )
                ) {
                    textNodes.push(node);
                }

            }

            textNodes.forEach((node) => {

                const originalText = node.textContent;

                if (!originalText.trim()) {
                    return;
                }

                let result = "";

                for (const character of originalText) {

                    if (/\s/.test(character)) {
                        result += character;
                    } else {
                        const randomIndex = Math.floor(
                            Math.random() * garbleCharacters.length
                        );

                        result += garbleCharacters[randomIndex];
                    }

                }

                node.textContent = result;

                if (node.parentElement) {
                    node.parentElement.classList.add("garbled-text");
                }

            });

            // 入力欄のプレースホルダーだけを見た目上変更
            const placeholders = target.querySelectorAll(
                "input[placeholder]"
            );

            placeholders.forEach((input) => {

                const original = input.placeholder;

                let garbled = "";

                for (const character of original) {

                    if (/\s/.test(character)) {
                        garbled += character;
                    } else {
                        const randomIndex = Math.floor(
                            Math.random() * garbleCharacters.length
                        );

                        garbled += garbleCharacters[randomIndex];
                    }

                }

                input.placeholder = garbled;

            });

        }

    }

});

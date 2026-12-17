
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
    // 演出3：サイト全体の文字化け
    // ======================================

    const effect = document.body.dataset.demoEffect;

    if (effect === "3") {

        const garbleCharacters = [
            "縺", "繧", "譁", "蜿", "逕",
            "莠", "繝", "譛", "縲", "謨",
            "蟄", "驛", "蜊", "謾", "譫",
            "ｽ", "ｯ", "∫", "ｭ", "�"
        ];

        // 文字化け変換関数
        function garbleText(originalText) {

            let result = "";

            for (const character of originalText) {

                // 空白・改行・数字・英字・記号は維持
                if (
                    /\s/.test(character) ||
                    /[a-zA-Z0-9]/.test(character)
                ) {
                    result += character;
                } else {

                    const randomIndex = Math.floor(
                        Math.random() * garbleCharacters.length
                    );

                    result += garbleCharacters[randomIndex];

                }

            }

            return result;
        }


        // ======================================
        // ページ全体のテキストを取得
        // ======================================

        const walker = document.createTreeWalker(
            document.body,
            NodeFilter.SHOW_TEXT
        );

        const textNodes = [];

        while (walker.nextNode()) {

            const node = walker.currentNode;
            const parent = node.parentElement;

            if (!parent) {
                continue;
            }

            // 対象外の要素
            const excludedElements = [
                "SCRIPT",
                "STYLE",
                "NOSCRIPT",
                "TEXTAREA"
            ];

            if (excludedElements.includes(parent.tagName)) {
                continue;
            }

            // 入力欄などの内部テキストは変更しない
            if (
                parent.closest(
                    "input, textarea, select, option"
                )
            ) {
                continue;
            }

            textNodes.push(node);

        }


        // ======================================
        // 取得した文字を文字化けさせる
        // ======================================

        textNodes.forEach((node) => {

            const originalText = node.textContent;

            if (!originalText.trim()) {
                return;
            }

            node.textContent = garbleText(originalText);

            if (node.parentElement) {
                node.parentElement.classList.add("garbled-text");
            }

        });


        // ======================================
        // プレースホルダーも文字化け
        // ======================================

        const placeholders = document.querySelectorAll(
            "input[placeholder], textarea[placeholder]"
        );

        placeholders.forEach((input) => {

            input.placeholder = garbleText(input.placeholder);

        });


        // ======================================
        // ページタイトルも文字化け
        // ======================================

        document.title = garbleText(document.title);

    }

});

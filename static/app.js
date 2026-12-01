JavaScript 

document.addEventListener("DOMContentLoaded", function () {
    const input = document.getElementById("userInput");
    const sendButton = document.getElementById("sendButton");
    const chatBox = document.getElementById("chatBox");

    if (!input || !sendButton || !chatBox) {hai 
        console.error("Chat elements not found");
        return;
    }

    function addMessage(message, type) {
        const div = document.createElement("div");
        div.className = "message " + type;
        div.textContent = message;
        chatBox.appendChild(div);
        chatBox.scrollTop = chatBox.scrollHeight;
        return div;
    }

    async function sendMessage() {
        const question = input.value.trim();

        if (!question) return;

        addMessage(question, "user-message");
        input.value = "";
        sendButton.disabled = true;

        const loading = addMessage("GK Kesari सोच रहा है...", "ai-message");

        try {
            const response = await fetch("/ask", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    question: question
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Server error");
            }

            loading.textContent = data.answer || "कोई जवाब नहीं मिला।";

        } catch (error) {
            loading.textContent = "समस्या: " + error.message;
        } finally {
            sendButton.disabled = false;
            input.focus();
        }
    }

    sendButton.addEventListener("click", sendMessage);

    input.addEventListener("keydown", function (event) {
        if (event.key === "Enter") {
            sendMessage();
        }
    });
});



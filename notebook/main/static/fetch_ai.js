const improveFeedback = document.getElementById("improve-text-feedback");
const improveStatus = document.getElementById("improve-text-status");
const textareaId = improveFeedback?.dataset.textareaId;
const noteTextarea =
    (textareaId ? document.getElementById(textareaId) : null) ||
    document.getElementById("id_text") ||
    document.querySelector('textarea[name="text"]');

if (noteTextarea) {
    const showAiError = (message) => {
        if (!improveFeedback) return;
        improveFeedback.textContent = message;
        improveFeedback.classList.remove("d-none");
    };

    const clearAiError = () => {
        if (!improveFeedback) return;
        improveFeedback.textContent = "";
        improveFeedback.classList.add("d-none");
    };

    noteTextarea.addEventListener("input", clearAiError);

    const aiActionConfigs = [
        {
            button: document.getElementById("improve-text-btn"),
            urlKey: "improveUrl",
            labelSelector: ".improve-btn-label",
            idleLabel: "Improve text",
            loadingLabel: "Improving...",
            emptyError: "Please enter some note text to improve.",
            pendingStatus: "Improving note text...",
            doneStatus: "Note text improved.",
            errorStatus: "Failed to improve note text.",
            fallbackError: "Failed to improve text.",
        },
        {
            button: document.getElementById("translate-uk-btn"),
            urlKey: "translateUrl",
            labelSelector: ".translate-btn-label",
            idleLabel: "Translate to Ukrainian",
            loadingLabel: "Translating...",
            emptyError: "Please enter some note text to translate.",
            pendingStatus: "Translating note text to Ukrainian...",
            doneStatus: "Note text translated to Ukrainian.",
            errorStatus: "Failed to translate note text.",
            fallbackError: "Failed to translate text.",
        },
        {
            button: document.getElementById("summarize-text-btn"),
            urlKey: "summarizeUrl",
            labelSelector: ".summarize-btn-label",
            idleLabel: "Summarize text",
            loadingLabel: "Summarizing...",
            emptyError: "Please enter some note text to summarize.",
            pendingStatus: "Summarizing note text...",
            doneStatus: "Note text summarized.",
            errorStatus: "Failed to summarize note text.",
            fallbackError: "Failed to summarize text.",
        },
        {
            button: document.getElementById("extract-skills-btn"),
            urlKey: "extractSkillsUrl",
            labelSelector: ".extract-skills-btn-label",
            idleLabel: "Extract technical skills",
            loadingLabel: "Extracting...",
            emptyError: "Please enter a job vacancy text to extract technical skills from.",
            pendingStatus: "Extracting technical skills...",
            doneStatus: "Technical skills extracted.",
            errorStatus: "Failed to extract technical skills.",
            fallbackError: "Failed to extract technical skills.",
        },
    ].filter((cfg) => cfg.button);

    const allAiButtons = aiActionConfigs.map((cfg) => cfg.button);

    for (const cfg of aiActionConfigs) {
        const { button, urlKey, labelSelector } = cfg;
        const spinner = button.querySelector(".spinner-border");
        const labelEl = button.querySelector(labelSelector);
        const noteForm = button.closest("form");

        button.addEventListener("click", async () => {
            clearAiError();
            const text = noteTextarea.value;
            if (!text.trim()) {
                showAiError(cfg.emptyError);
                noteTextarea.focus();
                return;
            }

            const csrfInput = noteForm?.querySelector('[name="csrfmiddlewaretoken"]');
            allAiButtons.forEach((btn) => { btn.disabled = true; });
            noteTextarea.readOnly = true;
            spinner?.classList.remove("d-none");
            if (labelEl) labelEl.textContent = cfg.loadingLabel;
            if (improveStatus) improveStatus.textContent = cfg.pendingStatus;

            try {
                const response = await fetch(button.dataset[urlKey], {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": csrfInput ? csrfInput.value : "",
                    },
                    body: JSON.stringify({ text }),
                });

                const data = await response.json().catch(() => ({}));
                if (!response.ok) {
                    throw new Error(data.error || cfg.fallbackError);
                }

                if (typeof data.text === "string") {
                    noteTextarea.value = data.text;
                    noteTextarea.dispatchEvent(new Event("input", { bubbles: true }));
                    if (improveStatus) improveStatus.textContent = cfg.doneStatus;
                }
            } catch (error) {
                showAiError(error.message || cfg.fallbackError);
                if (improveStatus) improveStatus.textContent = cfg.errorStatus;
            } finally {
                allAiButtons.forEach((btn) => { btn.disabled = false; });
                noteTextarea.readOnly = false;
                spinner?.classList.add("d-none");
                if (labelEl) labelEl.textContent = cfg.idleLabel;
            }
        });
    }
}
const codeInput = document.querySelector("#code-input");
const languageSelect = document.querySelector("#language");
const analyzeButton = document.querySelector("#analyze-button");
const results = document.querySelector("#results");
const resultCount = document.querySelector("#result-count");
const themeToggle = document.querySelector("#theme-toggle");

const escapeHtml = (value) => {
    const element = document.createElement("div");
    element.textContent = value;
    return element.innerHTML;
};

async function analyzeCode() {
    const code = codeInput.value;

    if (!code.trim()) {
        results.innerHTML = '<p class="error-message">Please enter code to analyze.</p>';
        resultCount.textContent = "0 findings";
        codeInput.focus();
        return;
    }

    analyzeButton.disabled = true;
    analyzeButton.firstElementChild.textContent = "Analyzing...";

    try {
        const response = await fetch("/api/analyze", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                language: languageSelect.value,
                code
            })
        });

        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Analysis failed");

        resultCount.textContent = `${data.findings.length} finding${data.findings.length === 1 ? "" : "s"}`;
        results.innerHTML = data.findings.map((finding) => `
            <article class="finding ${escapeHtml(finding.severity)}">
                <div class="finding-head">
                    <h3>${escapeHtml(finding.title)}</h3>
                    ${finding.line ? `<span class="finding-line">Line ${finding.line}</span>` : ""}
                </div>
                <p>${escapeHtml(finding.message)}</p>
                <p><strong>Suggestion:</strong> ${escapeHtml(finding.suggestion)}</p>
            </article>
        `).join("");
    } catch (error) {
        resultCount.textContent = "Error";
        results.innerHTML = `<p class="error-message">${escapeHtml(error.message)}</p>`;
    } finally {
        analyzeButton.disabled = false;
        analyzeButton.firstElementChild.textContent = "Analyze code";
    }
}

analyzeButton.addEventListener("click", analyzeCode);

codeInput.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") analyzeCode();
});

themeToggle.addEventListener("click", () => {
    document.body.classList.toggle("dark");
    themeToggle.textContent = document.body.classList.contains("dark") ? "☀" : "☾";
});

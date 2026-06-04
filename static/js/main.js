import { EditorState } from "@codemirror/state";
import { EditorView, keymap, lineNumbers } from "@codemirror/view";
import { defaultKeymap } from "@codemirror/commands";
import { python } from "@codemirror/lang-python";
import { oneDark } from "@codemirror/theme-one-dark";

const editors = {};

const EXAMPLES = {
    review: `class UserManager:
    def __init__(self):
        self.db = DatabaseConnection()

    def process_user(self, user_data):
        # God object violating SRP
        self.db.save(user_data)
        self.send_email(user_data['email'])
        self.update_analytics(user_data)

    def send_email(self, email):
        pass

    def update_analytics(self, data):
        pass`,
    tests: `def calculate_discount(price: float, discount_pct: float) -> float:
    if price < 0:
        raise ValueError("Price cannot be negative")
    if not (0 <= discount_pct <= 100):
        raise ValueError("Discount must be between 0 and 100")
    return price * (1 - (discount_pct / 100))`,
    bugs: `def append_item(item, items_list=[]):
    # Mutable default argument vulnerability
    items_list.append(item)
    return items_list`
};

function initCodeMirror(elementId) {
    const parent = document.getElementById(elementId);
    const state = EditorState.create({
        doc: "",
        extensions: [lineNumbers(), keymap.of(defaultKeymap), python(), oneDark]
    });
    editors[elementId] = new EditorView({ state, parent });
}

function handleTabSwitch(event) {
    const targetId = event.target.getAttribute("data-target");
    document.querySelectorAll(".tab-btn").forEach(btn => btn.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach(tab => tab.classList.remove("active"));
    event.target.classList.add("active");
    document.getElementById(targetId).classList.add("active");
}

function handleLoadExample(event) {
    const mode = event.target.getAttribute("data-mode");
    const editorId = event.target.getAttribute("data-editor");
    const view = editors[editorId];
    const code = EXAMPLES[mode];

    view.dispatch({
        changes: { from: 0, to: view.state.doc.length, insert: code }
    });
}

async function handleAnalyze(event) {
    const btn = event.target;
    const mode = btn.getAttribute("data-mode");
    const editorId = btn.getAttribute("data-editor");
    const resultId = btn.getAttribute("data-result");
    const code = editors[editorId].state.doc.toString();

    if (!code.trim()) return;

    btn.textContent = "Analyzing...";
    btn.disabled = true;
    renderLoading(resultId);

    try {
        const response = await fetch("/analyze", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ code, mode })
        });
        const data = await response.json();
        renderResult(data, resultId);
    } catch (error) {
        renderError(error, resultId);
    } finally {
        btn.textContent = mode === "tests" ? "Generate Tests" : mode === "bugs" ? "Hunt Bugs" : "Analyze Code";
        btn.disabled = false;
    }
}

function renderLoading(containerId) {
    const container = document.getElementById(containerId);
    container.innerHTML = "";

    const wrapper = document.createElement("div");
    wrapper.className = "loading-state";

    const spinner = document.createElement("div");
    spinner.className = "spinner";

    const text = document.createElement("span");
    text.textContent = "Analyzing code structure...";

    wrapper.appendChild(spinner);
    wrapper.appendChild(text);
    container.appendChild(wrapper);
}

function renderResult(data, containerId) {
    const container = document.getElementById(containerId);
    container.innerHTML = "";

    container.appendChild(createScoreElement(data.quality_score));

    if (data.summary) {
        container.appendChild(createSummaryElement(data.summary));
    }

    if (data.issues && data.issues.length > 0) {
        data.issues.forEach(issue => container.appendChild(createIssueCard(issue)));
    }

    if (data.unit_tests) {
        container.appendChild(createTestBlock(data.unit_tests));
    }
}

function renderError(error, containerId) {
    const container = document.getElementById(containerId);
    container.innerHTML = "";

    const card = document.createElement("div");
    card.className = "issue-card error";

    const header = document.createElement("div");
    header.className = "issue-header";

    const badge = document.createElement("span");
    badge.className = "issue-type";
    badge.style.color = "var(--error-color)";
    badge.style.background = "rgba(248, 81, 73, 0.1)";
    badge.textContent = "Error";

    const desc = document.createElement("div");
    desc.className = "issue-desc";
    desc.textContent = error.message || "An unexpected error occurred.";

    header.appendChild(badge);
    card.appendChild(header);
    card.appendChild(desc);
    container.appendChild(card);
}

function createScoreElement(score) {
    const el = document.createElement("div");
    el.className = "score-card";

    const title = document.createElement("span");
    title.className = "score-title";
    title.textContent = "Quality Score";

    const val = document.createElement("span");
    val.className = "score-value";
    if (score < 50) val.classList.add("danger");
    else if (score < 80) val.classList.add("warning");
    val.textContent = `${score}/100`;

    el.appendChild(title);
    el.appendChild(val);
    return el;
}

function createSummaryElement(summary) {
    const el = document.createElement("div");
    el.className = "summary-card";
    el.textContent = summary;
    return el;
}

function createIssueCard(issue) {
    const card = document.createElement("div");
    card.className = "issue-card";

    const header = document.createElement("div");
    header.className = "issue-header";

    const badge = document.createElement("span");
    badge.className = "issue-type";
    badge.textContent = issue.type;

    const line = document.createElement("span");
    line.className = "issue-line";
    line.textContent = issue.line ? `Line ${issue.line}` : "Global";

    header.appendChild(badge);
    header.appendChild(line);

    const desc = document.createElement("div");
    desc.className = "issue-desc";
    desc.textContent = issue.description;

    card.appendChild(header);
    card.appendChild(desc);

    if (issue.fix) {
        const fix = document.createElement("div");
        fix.className = "issue-fix";
        fix.textContent = issue.fix;
        card.appendChild(fix);
    }

    return card;
}

function createTestBlock(codeText) {
    const block = document.createElement("div");
    block.className = "test-block";

    const header = document.createElement("div");
    header.className = "test-block-header";
    header.textContent = "Generated Tests (pytest)";

    const pre = document.createElement("pre");
    const code = document.createElement("code");
    code.textContent = codeText;

    pre.appendChild(code);
    block.appendChild(header);
    block.appendChild(pre);
    return block;
}

document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.addEventListener("click", handleTabSwitch);
});

document.querySelectorAll(".example-btn").forEach(btn => {
    btn.addEventListener("click", handleLoadExample);
});

document.querySelectorAll(".action-btn").forEach(btn => {
    btn.addEventListener("click", handleAnalyze);
});

initCodeMirror("editor-review");
initCodeMirror("editor-tests");
initCodeMirror("editor-bugs");
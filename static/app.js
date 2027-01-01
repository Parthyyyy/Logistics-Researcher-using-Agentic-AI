const $ = (id) => document.getElementById(id);
const WELCOME = "Enter a topic. Two agents will search the web and write a report. Then you can ask questions about it.";

mermaid.initialize({ startOnLoad: false, securityLevel: "strict" });

function add(text, kind) {
  const box = document.createElement("div");
  box.className = `message ${kind}`;
  if (kind === "agent") box.innerHTML = DOMPurify.sanitize(marked.parse(text)); // text from the web is never trusted
  else box.textContent = text;
  $("chat").append(box);
  box.scrollIntoView({ block: "start", behavior: "smooth" });
  return box;
}

async function drawCharts(box) {
  for (const code of box.querySelectorAll("code.language-mermaid")) {
    const chart = document.createElement("div");
    chart.textContent = code.textContent;
    try {
      if (!(await mermaid.parse(chart.textContent, { suppressErrors: true }))) continue; // leave the text if it can't be drawn
      code.parentElement.replaceWith(chart);
      await mermaid.run({ nodes: [chart] });
    } catch (error) { console.warn("Chart not drawn", error); }
  }
}

async function call(path, options) {
  const response = await fetch(path, options).catch(() => { throw new Error("The server can't be reached."); });
  const data = response.status === 204 ? {} : await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error ?? "Something went wrong. Try again.");
  return data;
}

async function listReports() {
  const names = await call("/reports");
  $("reports").replaceChildren(...names.map((name) => {
    const item = document.createElement("li"), button = document.createElement("button");
    button.textContent = name.slice(20, -3) || name;
    button.title = name.slice(0, 10);
    button.onclick = () => openReport(name);
    item.append(button);
    return item;
  }));
}

async function openReport(name) {
  try {
    const { content } = await call(`/reports/${encodeURIComponent(name)}`);
    $("chat").replaceChildren();
    await drawCharts(add(content, "agent"));
  } catch (error) { add(error.message, "error"); }
}

$("new").onclick = async () => {
  await call("/chats", { method: "POST" });
  $("chat").replaceChildren();
  add(WELCOME, "note");
};

$("form").onsubmit = async (event) => {
  event.preventDefault();
  const text = $("text").value.trim(), button = event.submitter ?? $("form").querySelector("button");
  if (!text) return;
  add(text, "user");
  $("text").value = "";
  button.disabled = true;
  const wait = add("Working on it. A new report can take several minutes.", "note");
  try {
    const answer = await call("/messages", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) });
    wait.remove();
    await drawCharts(add(answer.text, "agent"));
    if (answer.kind === "report") await listReports();
  } catch (error) {
    wait.remove();
    add(error.message, "error");
  }
  button.disabled = false;
  $("text").focus();
};

add(WELCOME, "note");
listReports().catch((error) => add(error.message, "error"));

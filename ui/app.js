const base = API_URL.replace(/\/+$/, "");
const $ = (id) => document.getElementById(id);

function showError(message) {
  $("error").textContent = message;
  $("error").hidden = !message;
}

async function checkHealth() {
  try {
    const res = await fetch(`${base}/health`);
    if (!res.ok) throw new Error(res.status);
    const info = await res.json();
    $("status").textContent = `Connected to ${info.model} (${info.quantization})`;
  } catch {
    $("status").textContent = `API not reachable at ${base}`;
  }
}

function addEntry(question) {
  const entry = document.createElement("article");
  entry.innerHTML = `
    <p class="q"><b>You</b><span></span></p>
    <p class="a"><b>Model</b><span class="waiting">Thinking. This can take a while on CPU…</span></p>
    <small></small>`;
  entry.querySelector(".q span").textContent = question;
  $("transcript").prepend(entry);
  return entry;
}

function describe(status, body) {
  if (status === 422 && Array.isArray(body?.detail)) {
    const problems = body.detail.map((d) => `${d.loc.at(-1)}: ${d.msg}`);
    return `The API rejected the request. ${problems.join("; ")}`;
  }
  return `The API returned an error (status ${status}).`;
}

async function ask(event) {
  event.preventDefault();
  const question = $("question").value.trim();
  if (!question) {
    showError("Type a question first.");
    return;
  }

  showError("");
  $("send").disabled = true;
  const entry = addEntry(question);

  try {
    const res = await fetch(`${base}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        max_new_tokens: Number($("tokens").value),
        temperature: Number($("temperature").value),
      }),
      signal: AbortSignal.timeout(300000),
    });
    const body = await res.json().catch(() => null);
    if (!res.ok || !body) throw new Error(describe(res.status, body));

    const answer = entry.querySelector(".a span");
    answer.className = "";
    answer.textContent = body.answer || "(empty answer)";
    entry.querySelector("small").textContent = `latency_ms: ${body.latency_ms}`;
    $("question").value = "";
  } catch (err) {
    entry.remove();
    if (err.name === "TimeoutError") {
      showError("No answer after 5 minutes. Try fewer tokens.");
    } else if (err instanceof TypeError) {
      showError(`Could not reach ${base}. Check that the server is running, port 8000 is public and config.js has the right address.`);
    } else {
      showError(err.message);
    }
  } finally {
    $("send").disabled = false;
  }
}

$("form").addEventListener("submit", ask);
$("temperature").addEventListener("input", (e) => {
  $("tempValue").textContent = Number(e.target.value).toFixed(1);
});
$("question").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    if (!$("send").disabled) $("form").requestSubmit();
  }
});

checkHealth();

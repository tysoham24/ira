const $ = (id) => document.getElementById(id);

const NODE_COLOR = { Stock: "#ffb56b", Customer: "#7bb0ff",
                     Country: "#8fe1c5", Transaction: "#c39bff" };

const cy = cytoscape({
  container: $("cy"),
  wheelSensitivity: 0.2,
  style: [
    { selector: "node", style: {
      "background-color": ele => NODE_COLOR[ele.data("label")] || "#8792a8",
      "label": ele => ele.data("caption") || "",
      "color": "#e6ecf5", "font-size": "10px", "text-outline-width": 2,
      "text-outline-color": "#0a0f1a", "text-valign": "center",
      "text-halign": "center", "width": 26, "height": 26,
    }},
    { selector: "node[label='Transaction']", style: { width: 16, height: 16, "font-size": "8px" }},
    { selector: "edge", style: {
      "curve-style": "bezier", "target-arrow-shape": "triangle",
      "line-color": "#1e2740", "target-arrow-color": "#1e2740",
      "width": 1.2, "font-size": "9px", "color": "#8792a8",
      "text-background-color": "#0a0f1a", "text-background-opacity": 0.9,
      "text-background-padding": "2px", "label": "data(type)",
    }},
  ],
});

async function loadKpis() {
  try {
    const r = await fetch("/stats");
    const s = await r.json();
    const parts = [];
    for (const [k, v] of Object.entries(s.nodes || {}))
      parts.push(`<span class="pill">${k} <b>${v.toLocaleString()}</b></span>`);
    for (const [k, v] of Object.entries(s.relationships || {}))
      parts.push(`<span class="pill">${k} <b>${v.toLocaleString()}</b></span>`);
    $("kpis").innerHTML = parts.join("");
  } catch { $("kpis").innerHTML = '<span class="pill">Neo4j offline</span>'; }
}
loadKpis();

function captionFor(node) {
  const label = (node.labels || [])[0] || "Node";
  const p = node.props || {};
  if (label === "Stock") return p.code || "";
  if (label === "Customer") return p.id || "";
  if (label === "Country") return p.name || "";
  if (label === "Transaction") return "";
  return label;
}

function renderGraph(sub) {
  cy.elements().remove();
  if (!sub) return;
  const elements = [];
  for (const n of (sub.nodes || [])) {
    const label = (n.labels || [])[0] || "Node";
    elements.push({ data: { id: n.id, label, caption: captionFor(n),
                            props: n.props } });
  }
  const seen = new Set();
  for (const e of (sub.edges || [])) {
    const k = `${e.source}->${e.target}:${e.type}`;
    if (seen.has(k)) continue;
    seen.add(k);
    elements.push({ data: { id: k, source: e.source, target: e.target, type: e.type } });
  }
  cy.add(elements);
  cy.layout({ name: "cose-bilkent", animate: false, idealEdgeLength: 60,
              nodeRepulsion: 4500, edgeElasticity: 0.45, gravity: 0.25 }).run();
}

function renderTable(elId, rows, keyOrder) {
  const el = $(elId);
  if (!rows || !rows.length) { el.innerHTML = '<div class="row-item k">(none)</div>'; return; }
  const keys = keyOrder || Object.keys(rows[0]);
  el.innerHTML = rows.map(r => (
    '<div class="row-item">' +
    keys.map(k => `<span class="k">${k}:</span> ${JSON.stringify(r[k])}`).join("  ") +
    '</div>'
  )).join("");
}

async function ask() {
  const question = $("q").value.trim();
  if (!question) return;
  $("ask").disabled = true; $("ask").textContent = "Thinking…";
  $("cypher").textContent = "…";
  $("fused").innerHTML = "";
  $("rows").innerHTML = "";
  $("vectorhits").innerHTML = "";
  $("latency").textContent = "…";
  try {
    const r = await fetch("/query", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({ question, top_k: parseInt($("k").value, 10) }),
    });
    const data = await r.json();
    $("cypher").textContent = data.cypher || "(no cypher generated)";
    $("fused").innerHTML = (data.fused || []).map(f =>
      `<li>${f.code} <span class="score">${f.score}</span></li>`
    ).join("");
    renderTable("rows", data.cypher_rows, null);
    renderTable("vectorhits", data.vector_hits, ["code", "description", "score"]);
    renderGraph(data.subgraph);
    $("latency").textContent = `${data.latency_ms} ms · ${(data.cypher_rows||[]).length} rows · ${(data.vector_hits||[]).length} vector hits`;
  } catch (e) {
    $("cypher").textContent = `error: ${e}`;
  } finally {
    $("ask").disabled = false; $("ask").textContent = "Ask";
  }
}
$("ask").addEventListener("click", ask);
$("q").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) ask();
});

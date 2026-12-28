const statsBox = document.getElementById("stats");
const pendingBox = document.getElementById("pending");
const recentBody = document.getElementById("recent");

const STAT_LABELS = [
  ["pending_approval", "Waiting for approval"],
  ["open", "Open"],
  ["answered", "Answered"],
  ["auto_resolved", "Auto-resolved"],
  ["rejected", "Rejected"],
];

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = text;
  if (className) node.className = className;
  return node;
}

async function getJSON(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} answered ${response.status}`);
  return response.json();
}

function renderStats(stats) {
  const tiles = STAT_LABELS.map(([key, label]) => {
    const tile = el("div", null, "stat");
    tile.append(el("strong", stats.by_status[key] || 0), el("span", label));
    return tile;
  });
  statsBox.replaceChildren(...tiles);
}

function pendingCard(ticket) {
  const card = el("article", null, "pending");
  const who = ticket.customer || "Unknown customer";
  const due = ticket.sla_due.replace("T", " ");
  const meta = `${ticket.ticket_id} · ${who} · ${ticket.category} · ${ticket.priority} · reply by ${due}`;

  const draft = el("textarea");
  draft.value = ticket.draft;
  draft.rows = 4;
  draft.maxLength = 1000;

  const approve = el("button", "Approve & send");
  const reject = el("button", "Reject", "secondary");
  approve.addEventListener("click", () => decide(card, ticket.ticket_id, "approve", { reply: draft.value }));
  reject.addEventListener("click", () => decide(card, ticket.ticket_id, "reject", {}));

  const actions = el("div", null, "actions");
  actions.append(approve, reject);
  card.append(el("p", meta, "meta"), el("p", `Customer wrote: ${ticket.message}`), draft, actions);
  return card;
}

function renderPending(tickets) {
  if (tickets.length === 0) {
    pendingBox.replaceChildren(el("p", "Nothing waiting. All caught up.", "hint"));
    return;
  }
  pendingBox.replaceChildren(...tickets.map(pendingCard));
}

function renderRecent(tickets) {
  const rows = tickets.map((t) => {
    const row = document.createElement("tr");
    const cells = [t.ticket_id, t.received_at.replace("T", " "), t.customer, t.category, t.priority, t.team, t.status];
    for (const value of cells) row.append(el("td", value || "-"));
    return row;
  });
  recentBody.replaceChildren(...rows);
}

async function decide(card, ticketId, action, body) {
  for (const button of card.querySelectorAll("button")) button.disabled = true;
  try {
    const response = await fetch(`/api/manager/tickets/${encodeURIComponent(ticketId)}/${action}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!response.ok) {
      const data = await response.json();
      alert(typeof data.detail === "string" ? data.detail : "The reply cannot be empty.");
    }
  } catch {
    alert("Could not reach the server.");
  }
  load();
}

async function load() {
  try {
    const [stats, pending, recent] = await Promise.all([
      getJSON("/api/manager/stats"),
      getJSON("/api/manager/pending"),
      getJSON("/api/manager/tickets"),
    ]);
    renderStats(stats);
    renderPending(pending);
    renderRecent(recent);
  } catch {
    pendingBox.replaceChildren(el("p", "Could not load tickets. Is the server running?", "hint"));
  }
}

document.getElementById("refresh").addEventListener("click", load);
load();
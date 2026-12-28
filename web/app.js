const ticketForm = document.getElementById("ticket-form");
const lookupForm = document.getElementById("lookup-form");
const result = document.getElementById("result");

const STATUS_TEXT = {
  open: "Open - our team is on it",
  pending_approval: "Received - a specialist is preparing your answer",
  answered: "Answered",
  auto_resolved: "Answered",
  rejected: "Could not be processed",
};

function show(lines, isError) {
  const paragraphs = lines.map(([label, value]) => {
    const p = document.createElement("p");
    if (label) {
      const strong = document.createElement("strong");
      strong.textContent = label + ": ";
      p.append(strong);
    }
    p.append(value);
    return p;
  });
  result.replaceChildren(...paragraphs);
  result.classList.toggle("error", isError);
  result.hidden = false;
}

function showTicket(ticket) {
  const lines = [
    [null, ticket.reply],
    ["Ticket", ticket.ticket_id],
    ["Status", STATUS_TEXT[ticket.status] || ticket.status],
  ];
  if (ticket.team) lines.push(["Team", ticket.team]);
  if (ticket.sla_due) lines.push(["Reply by", ticket.sla_due.replace("T", " ")]);
  show(lines, false);
}

function showError(text) {
  show([[null, text]], true);
}

async function send(form, url, options) {
  const button = form.querySelector("button");
  const label = button.textContent;
  button.disabled = true;
  button.textContent = "Please wait...";
  try {
    const response = await fetch(url, options);
    const data = await response.json();
    if (response.ok) {
      showTicket(data);
      return true;
    }
    showError(typeof data.detail === "string" ? data.detail : "Please check what you typed and try again.");
  } catch {
    showError("Could not reach TechBD. Check your connection and try again.");
  } finally {
    button.disabled = false;
    button.textContent = label;
  }
  return false;
}

ticketForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const ok = await send(ticketForm, "/api/tickets", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      phone: ticketForm.phone.value,
      message: ticketForm.message.value,
    }),
  });
  if (ok) ticketForm.message.value = "";
});

lookupForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const id = encodeURIComponent(lookupForm.ticket_id.value.trim());
  const phone = encodeURIComponent(lookupForm.phone.value.trim());
  send(lookupForm, `/api/tickets/${id}?phone=${phone}`, {});
}); 
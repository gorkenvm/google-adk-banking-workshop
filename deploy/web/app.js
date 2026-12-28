"use strict";

const byId = id => document.getElementById(id);
const input = byId("question");
const messages = byId("messages");
const log = byId("conversation");
const shortcuts = document.querySelectorAll("[data-question]");
const appName = "bank_assistant";
const userId = "user"; // Fixed synthetic account for the instructor demo.
let sessionId;
let busy = false;
let waiting = false;
let failed = false;

fetch("/environment").then(r => r.json()).then(({revision}) => {
  byId("environment").textContent = revision ? "Cloud Run · Demo" : "Yerel demo";
  byId("environment").title = revision || "Bu bilgisayarda çalışıyor";
}).catch(() => { byId("environment").textContent = "Bağlantı kurulamadı"; });

function controls() {
  const locked = busy || waiting || failed;
  input.disabled = locked;
  input.placeholder = failed ? "Yeni sohbet başlatın" : waiting ? "Onayınız bekleniyor…" : "Mesajınızı yazın…";
  byId("sendButton").disabled = locked || !input.value.trim();
  byId("reset").disabled = busy;
  shortcuts.forEach(button => { button.disabled = locked; });
}

function bubble(text, kind = "") {
  const item = document.createElement("div");
  item.className = "bubble " + kind;
  item.textContent = text;
  messages.append(item);
  return item;
}

async function post(path, payload) {
  const response = await fetch(path, {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload), signal: AbortSignal.timeout(90000)
  });
  if (!response.ok) {
    const error = new Error();
    error.status = response.status;
    throw error;
  }
  return response.json();
}

// Confirmation is a reply to the ADK request, not another text prompt.
function askApproval(call) {
  const original = call.args?.originalFunctionCall;
  const issue = original?.args?.request?.issue;
  const labels = {card_not_working: "Kart çalışmıyor", atm_retained: "ATM kartı yuttu"};
  if (original?.name !== "open_ticket" || !call.id || !Object.hasOwn(labels, issue)) throw new Error();
  waiting = true;
  const box = bubble("Demo destek kaydı açılsın mı?", "confirm");
  const title = document.createElement("strong");
  title.textContent = labels[issue];
  box.prepend(title);
  const choices = document.createElement("div");
  choices.className = "decisions";
  for (const confirmed of [false, true]) {
    const button = document.createElement("button");
    button.textContent = confirmed ? "Onayla" : "Reddet";
    if (confirmed) button.className = "approve";
    button.onclick = () => {
      if (busy || !waiting) return;
      choices.remove();
      waiting = false;
      turn({functionResponse: {id: call.id, name: call.name, response: {confirmed}}},
           confirmed ? "Onayladım" : "Reddettim");
    };
    choices.append(button);
  }
  box.append(choices);
}

function render(events) {
  if (events.some(e => e.errorCode)) throw new Error();
  const parts = events.flatMap(e => e.content?.parts || []);
  const confirmations = parts.map(p => p.functionCall)
    .filter(call => call?.name === "adk_request_confirmation");
  if (confirmations.length > 1) throw new Error();
  if (confirmations.length) return askApproval(confirmations[0]);
  const answer = parts.filter(p => p.text && !p.thought).map(p => p.text).join("").trim();
  if (!answer) throw new Error();
  const balance = parts.find(p => p.functionResponse?.name === "get_balance")?.functionResponse.response;
  if (balance?.status === "ok" && balance.currency === "TRY" &&
      answer === String(balance.amount).replace(".", ",") + " TL") {
    const item = bubble("Kullanılabilir bakiye", "balance");
    const value = document.createElement("strong");
    value.textContent = answer;
    item.append(value);
  } else {
    bubble(answer);
  }
}

async function turn(part, label) {
  if (busy || waiting || failed) return;
  busy = true;
  controls();
  byId("welcome").hidden = true;
  bubble(label, "user");
  const progress = bubble("Fora yanıtlıyor…", "pending");
  log.scrollTop = log.scrollHeight;
  try {
    if (!sessionId) {
      const session = await post(`/apps/${appName}/users/${userId}/sessions`, {});
      if (!session.id) throw new Error();
      sessionId = session.id;
    }
    const events = await post("/run", {
      appName, userId, sessionId, newMessage: {role: "user", parts: [part]}
    });
    render(events);
  } catch (error) {
    failed = true; // Never replay a possibly completed action automatically.
    const reason = {
      401: "Oturum açın veya bulut bağlantısını yenileyin.",
      403: "Erişim izni yok. Bulut bağlantısını kontrol edin.",
      404: "Oturum bulunamadı.",
      429: "İstek sınırına ulaşıldı.",
      503: "Servis şu anda kullanılamıyor. Cloud Run durumunu kontrol edin."
    }[error.status];
    bubble(reason || "Sonuç alınamadı. İşlemin durumunu doğrulayamadık.", "error");
  } finally {
    progress.remove();
    busy = false;
    controls();
    log.scrollTop = log.scrollHeight;
    if (!input.disabled && matchMedia("(pointer:fine)").matches) input.focus();
  }
}

document.querySelector("form").onsubmit = event => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text || input.disabled) return;
  input.value = "";
  turn({text}, text);
};
input.oninput = controls;
input.onkeydown = event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    input.form.requestSubmit();
  }
};
shortcuts.forEach(button => {
  button.onclick = () => {
    input.value = button.dataset.question;
    input.form.requestSubmit();
  };
});
byId("reset").onclick = () => {
  if (busy) return;
  sessionId = null;
  waiting = failed = false;
  input.value = "";
  messages.replaceChildren();
  byId("welcome").hidden = false;
  controls();
};
controls();

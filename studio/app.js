"use strict";
const input = el("prompt");
const mode = el("mode");
const chats = [];
let active, busy = false;
function openChat(chat) {
  if (busy) return;
  active = chat;
  mode.value = chat.mode;
  input.value = chat.draft || "";
  el("status").textContent = "";
  if (el("panel").classList.contains("open")) setMenu(false);
  render();
}
function fresh() {
  openChat({mode:mode.value, turns:[]});
}
function renderRecent() {
  el("recent").replaceChildren();
  for (const chat of chats) {
    const title = chat.turns[0]?.text ?? ("Draft (" + chat.mode + ") " + chat.draft);
    const button = node("button", title, chat === active ? "active" : "");
    button.disabled = busy;
    if (chat === active) button.setAttribute("aria-current", "true");
    button.title = chat.mode;
    button.onclick = () => openChat(chat);
    el("recent").append(button);
  }
}
function render() {
  renderRecent();
  el("intro").hidden = active.turns.length > 0;
  el("guide").textContent = active.mode === "blind"
    ? "Ask in Nuer and compare two anonymous replies."
    : "Chat with Nuer GPT " + active.mode + " and review its replies.";
  const list = el("messages");
  list.replaceChildren();
  for (const [index, turn] of active.turns.entries()) {
    const answers = node("div", undefined, "answers");
    turn.outputs.forEach((result, i) => {
      const card = node("article");
      card.append(node("b", turn.labels[i]), node("div", result.text || "[No reply]", "reply"));
      if (result.capped) card.append(node("small", "Reply limit reached"));
      answers.append(card);
    });
    const button = node("button", turn.saved ? "✓ Feedback saved" : "Rate replies", "rate");
    button.disabled = !!turn.saved || busy;
    button.onclick = () => review(turn, active.turns.slice(0, index));
    list.append(node("div", turn.text, "user"), answers, button);
  }
  el("scroll").scrollTop = el("scroll").scrollHeight;
}
function lock(value) {
  busy = value;
  for (const control of document.querySelectorAll("main button,aside button,#mode,#prompt")) {
    if (!control.classList.contains("rate")) control.disabled = value;
  }
  render();
}
mode.onchange = fresh;
el("new").onclick = fresh;
const mobile = matchMedia("(max-width:760px)");
function setMenu(open) {
  el("panel").classList.toggle("open", open);
  el("menu").setAttribute("aria-expanded", String(open));
  document.querySelector("main").inert = open;
  if (open) el("closeSide").focus();
  else if (mobile.matches) el("menu").focus();
}
el("menu").onclick = () => setMenu(true);
el("closeSide").onclick = () => setMenu(false);
el("panel").addEventListener("keydown", event => {
  if (event.key === "Escape" && mobile.matches) setMenu(false);
});
mobile.addEventListener("change", () => {
  const panelFocus = el("panel").contains(document.activeElement);
  if (mobile.matches && !panelFocus) return;
  setMenu(false);
  if (!mobile.matches && panelFocus) input.focus();
});
el("clear").onclick = async () => {
  if (!confirm("Clear unsaved chats for all tabs on this local server? Submitted reviews will remain.")) return;
  lock(true);
  try {
    await post("/clear", {});
    chats.length = 0;
    lock(false);
    fresh();
  } catch (err) {
    lock(false);
    el("status").textContent = err.message;
  }
};
input.oninput = () => {
  active.draft = input.value;
  if (active.turns.length) return;
  // Keep first-message drafts in this tab only, just like sent chats.
  const index = chats.indexOf(active);
  if (active.draft.trim()) {
    if (index < 0) chats.unshift(active);
  } else if (index >= 0) {
    chats.splice(index, 1);
  }
  renderRecent();
};
installLetters(input);
for (const button of document.querySelectorAll("#ideas button")) {
  button.onclick = () => {
    input.value = button.dataset.text;
    input.oninput();
    input.focus();
  };
}
input.onkeydown = event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    el("composer").requestSubmit();
  }
};
el("composer").onsubmit = async event => {
  event.preventDefault();
  const text = input.value.trim();
  if (busy || !text) return;
  lock(true);
  el("status").textContent = "Generating on this device…";
  try {
    const result = await post("/chat", {text, mode:active.mode, parent:active.turns.at(-1)?.id});
    const labels = active.mode === "blind" ? ["Reply A", "Reply B"] : ["Nuer GPT " + active.mode];
    if (!chats.includes(active)) chats.unshift(active);
    active.turns.push({...result, text, labels});
    input.value = active.draft = "";
    el("status").textContent = "";
  } catch (err) {
    el("status").textContent = err.message;
  } finally {
    lock(false);
    input.focus();
  }
};
fresh();

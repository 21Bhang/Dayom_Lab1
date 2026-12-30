"use strict";
const el = id => document.getElementById(id);
function node(tag, text, cls) {
  const item = document.createElement(tag);
  if (text !== undefined) item.textContent = text;
  if (cls) item.className = cls;
  return item;
}
async function post(path, payload) {
  const response = await fetch(path, {
    method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed. Check the local server.");
  return data;
}
const dimensions = ["meaning", "grammar", "spelling", "naturalness"];
const form = el("feedback");
let selected;
function dropdown(parent, title, name, options) {
  const label = node("label", title);
  const select = node("select");
  select.name = name;
  select.required = true;
  select.add(new Option("Choose", ""));
  for (const value of options) select.add(new Option(value, value));
  label.append(select);
  parent.append(label);
}
function review(turn, previous = []) {
  selected = turn;
  form.reset();
  el("problem").textContent = "";
  const scores = el("scores");
  scores.replaceChildren();
  if (previous.length) {
    const context = node("details");
    context.open = true;
    context.append(node("summary", "Earlier messages for context"));
    for (const prior of previous) {
      context.append(node("div", prior.text, "user"));
      prior.outputs.forEach((response, i) => {
        context.append(node("b", prior.labels[i]), node("div", response.text || "[No reply]", "reply"));
      });
    }
    scores.append(context, node("h3", "Replies to rate"));
  }
  scores.append(node("div", turn.text, "user"));
  turn.outputs.forEach((result, i) => {
    const box = node("fieldset");
    box.append(node("legend", turn.labels[i]), node("div", result.text || "[No reply]", "reply"));
    for (const key of dimensions) {
      dropdown(box, key[0].toUpperCase()+key.slice(1), key+i, [1,2,3,4,5]);
    }
    el("scores").append(box);
  });
  if (turn.outputs.length === 2) dropdown(el("scores"), "Preferred reply ", "choice", ["A","B","tie","neither"]);
  el("modal").showModal();
  el("modal").scrollTop = 0;
}
el("dismiss").onclick = () => el("modal").close();
el("modal").oncancel = event => { if (el("save").disabled) event.preventDefault(); };
form.onsubmit = async event => {
  event.preventDefault();
  if (form.hasAttribute("aria-busy")) return;
  const values = new FormData(form);
  const ratings = selected.outputs.map((_, i) =>
    Object.fromEntries(dimensions.map(k => [k, Number(values.get(k+i))])));
  const controls = [...form.elements].filter(control => !control.disabled);
  form.setAttribute("aria-busy", "true");
  el("problem").textContent = "";
  for (const control of controls) control.disabled = true;
  try {
    const payload = {id:selected.id, ratings, choice:values.get("choice"),
      consent:values.has("consent"), dialect:values.get("dialect"),
      notes:values.get("notes"), correction:values.get("correction")};
    if (window.pilotRate) {
      await window.pilotRate(payload);
      el("modal").close();
      return;
    }
    await post("/review", payload);
    selected.saved = true;
    el("modal").close();
    render();
  } catch (err) {
    el("problem").textContent = err.message;
  } finally {
    for (const control of controls) control.disabled = false;
    form.removeAttribute("aria-busy");
    if (el("modal").open) el("save").focus();
  }
};
el("modal").onclose = () => {
  selected = null;
  form.reset();
  el("scores").replaceChildren();
};

function installLetters(input) {
  const status = el("status");
  const warning = "Shorten your message to insert this letter or mark.";
  input.addEventListener("input", () => {
    if (status.textContent === warning) status.textContent = "";
  });
  for (const key of ["ɛ","ɔ","ŋ","ɣ","ä","ë","ö","i̱","◌̱"]) {
    const button = node("button", key);
    button.type = "button";
    const value = key.replace("◌", "");
    if (value !== key) button.setAttribute("aria-label", "Add a combining underline");
    button.onclick = () => {
      const start = input.selectionStart, end = input.selectionEnd;
      if (input.value.length - (end - start) + value.length > input.maxLength) {
        status.textContent = warning;
      } else {
        input.setRangeText(value, start, end, "end");
        input.dispatchEvent(new Event("input", {bubbles: true}));
      }
      input.focus();
    };
    el("letters").append(button);
  }
}

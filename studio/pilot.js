"use strict";
let state, last, previous, pending = false;
const input = el("prompt");
function request(action, data={}) {
  return post("/pilot-api", {action, token:state?.token, task:state?.task?.id, ...data});
}
function focusVisit() {
  if (!state) return el("code").focus();
  if (state.finished) return el("reset").focus();
  (el("rate").hidden ? input : el("rate")).focus();
}
el("modal").addEventListener("close", focusVisit);
async function run(fn) {
  if (pending) return;
  pending = true;
  el("status").textContent = "Working locally…";
  document.querySelector("main").inert = true;
  try {
    await fn();
    el("status").textContent = "";
  } catch (error) {
    el("status").textContent = error.message;
  } finally {
    pending = false;
    document.querySelector("main").inert = false;
    focusVisit();
  }
}
function advance(next) {
  state = next;
  last = null;
  previous = [];
  input.value = "";
  el("thread").replaceChildren();
  el("join").reset();
  el("welcome").hidden = true;
  el("back").hidden = !next.finished;
  el("visit").hidden = el("dock").hidden = !!next.finished;
  el("done").hidden = !next.finished;
  el("scroll").scrollTop = 0;
  if (next.finished) return;
  el("step").textContent = "Task " + (11-next.remaining) + " of 10";
  el("progress").value = 11-next.remaining;
  el("title").textContent = next.task.title;
  el("instruction").textContent = next.task.prompt;
  el("composer").hidden = false;
  el("rate").hidden = true;
}
el("join").onsubmit = e => {
  e.preventDefault();
  run(async () => advance(await request("start",{code:el("code").value, consent:el("agree").checked})));
};
el("skip").onclick = () => {
  if (confirm("Skip without saving the conversation?")) run(async () => advance(await request("skip")));
};
el("pause").onclick = () => {
  if (confirm("Leave this task? Resume later using your code. Unsaved replies will be cleared.")) {
    run(async () => { await request("stop"); location.reload(); });
  }
};
el("reset").onclick = () => location.reload();
el("rate").onclick = () => review(last, previous);
window.pilotRate = async data => advance(await request("rate", data));
for (const key of ["ɛ","ɔ","ŋ","ɣ","ä","ë","ö","i̱","◌̱"]) {
  const button = node("button",key);
  button.type = "button";
  button.onclick = () => {
    input.setRangeText(key.replace("◌",""),input.selectionStart,input.selectionEnd,"end");
    input.focus();
  };
  el("letters").append(button);
}
input.onkeydown = e => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    el("composer").requestSubmit();
  }
};
el("composer").onsubmit = e => {
  e.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  run(async () => {
    const first = !last;
    const result = await request("send",{text});
    if (last) previous.push(last);
    last = {...result, text, labels:["Reply A","Reply B"]};
    const answers = node("div",undefined,"answers");
    result.outputs.forEach((output,i) => {
      const box = node("article");
      box.append(node("b",last.labels[i]),node("div",output.text || "[No reply]","reply"));
      if (output.capped) box.append(node("small","Reply limit reached"));
      answers.append(box);
    });
    el("thread").append(node("div",text,"user"),answers);
    input.value = "";
    if (first && state.task.follow) {
      el("instruction").textContent = state.task.follow;
      el("thread").append(node("div",state.task.follow,"task"));
    } else {
      el("composer").hidden = true;
      el("rate").hidden = false;
    }
    el("scroll").scrollTop = el("scroll").scrollHeight;
  });
};

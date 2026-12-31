import * as composer from "./composer.js";
import * as state from "./state.js";
import * as api from "./api.js";
import * as view from "./render.js";
import * as settings from "./preferences.js";
import {download} from "./export.js";
const el=id=>document.getElementById(id);
const field=el("text"), picker=el("model");
let prefs=settings.defaults, active=state.fresh(), chats=[], controller=null, ready=false;
const status=text=>{ el("status").textContent=text; };
function lock() {
  const busy=!!controller;
  for (const control of document.querySelectorAll("main button,aside button,main select,textarea"))
    control.disabled=busy || !ready;
  el("messages").setAttribute("aria-busy", String(busy));
  el("stop").disabled=false;
  el("stop").hidden=!busy;
  el("send").hidden=busy;
}
function render() {
  el("intro").hidden=!!active.turns.length;
  el("messages").replaceChildren(...view.cards(active,status,()=>{
    if (!composer.canReplaceDraft(field)) return;
    state.undo(active);
    open(active);
    field.focus();
  }));
  el("recent").replaceChildren(...state.visible(chats).map(c=>
    view.link(state.title(c),active===c,()=>open(c))));
  el("scroll").scrollTop=el("scroll").scrollHeight;
  lock();
}
const narrow = matchMedia("(max-width: 760px)");
function sidebar(show) {
  el("side").classList.toggle("open", show);
  el("menu").setAttribute("aria-expanded", String(show));
  document.querySelector("main").inert = show;
  if (show) el("close").focus();
  else if (narrow.matches) el("menu").focus();
}
narrow.addEventListener("change", () => {
  if (!narrow.matches || el("side").contains(document.activeElement)) sidebar(false);
});
el("side").onkeydown = event => {
  if (event.key === "Escape" && narrow.matches) sidebar(false);
};
function open(chat) {
  // Retain unfinished first prompts only in the current tab.
  if (active !== chat && !active.turns.length && active.draft.trim()) {
    chats=state.recent(chats,active);
  }
  chats=state.visible(chats);
  active=chat;
  field.value=chat.draft;
  picker.value=chat.model;
  if (el("side").classList.contains("open")) sidebar(false);
  status("");
  render();
}
field.oninput=()=>{active.draft=field.value};
el("new").onclick=picker.onchange=()=>open(state.fresh(picker.value));
el("menu").onclick=()=>sidebar(true);
el("close").onclick=()=>sidebar(false);
el("clear").onclick=()=>{
  if (confirm("Clear all conversations in this tab?")) {
    active.draft="";
    chats=[];
    open(state.fresh(picker.value));
  }
};
settings.bind(el("options"),el("temp"),el("limit"),value=>{prefs=value});
el("settings").onclick=()=>{
  settings.write(el("temp"),el("limit"),prefs);
  el("download").disabled=!active.turns.length;
  el("options").showModal();
};
el("download").onclick=()=>download(active,el("format").value);
async function send(text) {
  controller=new AbortController();
  lock();
  el("stop").focus();
  status("Generating locally… Press Escape to stop waiting.");
  try {
    const result=await api.complete(active.model,state.messages(active,text),prefs,controller.signal);
    if (controller.signal.aborted) return;
    state.append(active,text,result);
    chats=state.recent(chats,active);
    field.value="";
    status("");
  } catch (err) {
    status(controller.signal.aborted?"Stopped. Your draft is preserved.":err.message);
  } finally {
    controller=null;
    render();
    field.focus();
  }
}
composer.bind(field,el("compose"),el("keys"));
el("stop").onclick=()=>controller?.abort();
document.addEventListener("keydown", event => {
  if (controller && event.key === "Escape" && !event.isComposing) {
    event.preventDefault();
    controller.abort();
  }
});
el("compose").onsubmit=event=>{
  event.preventDefault();
  const text=composer.clean(field.value);
  if (!ready || controller) return;
  if (!text) return status("Write a message before sending.");
  if (!composer.fits(text)) return status("Shorten the message to 1,200 characters.");
  send(text);
};
lock();
try {
  settings.populate(picker,await api.discover());
  ready=true;
  el("online").textContent="● Local";
  open(state.fresh(picker.value));
} catch {
  el("online").textContent="Offline";
  status("Check the local server and reload.");
}

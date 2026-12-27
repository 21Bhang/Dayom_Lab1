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
  el("stop").disabled=false;
  el("stop").hidden=!busy;
  el("send").hidden=busy;
}
function render() {
  el("intro").hidden=!!active.turns.length;
  el("messages").replaceChildren(...view.cards(active,status,()=>{
    state.undo(active);
    open(active);
  }));
  el("recent").replaceChildren(...state.visible(chats).map(c=>
    view.link(state.title(c),active===c,()=>open(c))));
  el("scroll").scrollTop=el("scroll").scrollHeight;
  lock();
}
function open(chat) {
  active=chat;
  field.value=chat.draft;
  picker.value=chat.model;
  el("side").classList.remove("open");
  status("");
  render();
}
field.oninput=()=>{active.draft=field.value};
el("new").onclick=picker.onchange=()=>open(state.fresh(picker.value));
el("menu").onclick=()=>el("side").classList.add("open");
el("close").onclick=()=>el("side").classList.remove("open");
el("clear").onclick=()=>{
  if (confirm("Clear all conversations in this tab?")) {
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
  status("Generating locally…");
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

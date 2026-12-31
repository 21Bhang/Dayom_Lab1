export function node(tag,text) {
  const item=document.createElement(tag);
  if (text!==undefined) item.textContent=text;
  return item;
}
export function button(label,action) {
  const b=node("button",label);
  b.type="button";
  b.onclick=action;
  return b;
}
export const label = model => "Nuer GPT "+model;
export const size = t => t.tokens+" tokens"+(t.reason==="length"?" · Reply limit reached":"");
export const details = t => size(t)+(t.dropped?" · "+t.dropped+" older messages omitted":"");
const latestCopy = new WeakMap();
export async function copy(text,status) {
  const request = {};
  latestCopy.set(status,request);
  let message="Copied.";
  try { await navigator.clipboard.writeText(text); }
  catch { message="Select the reply and copy it manually."; }
  if (latestCopy.get(status) === request) {
    latestCopy.delete(status);
    status(message);
  }
}
export function user(text) {
  const card=node("article");
  card.className="user";
  card.append(node("div",text));
  return card;
}
export function answer(t,model,status,number=1) {
  const card=node("article");
  const reply=node("div",t.reply);
  reply.lang="nus";
  const copyButton = button("Copy", () => copy(t.reply,status));
  copyButton.setAttribute("aria-label", "Copy " + label(model) + " reply " + number);
  card.append(node("b",label(model)),reply,node("small",details(t)),copyButton);
  return card;
}
export function cards(chat,status,edit) {
  return chat.turns.flatMap((t,i)=>{
    const reply=answer(t,chat.model,status,i+1);
    if (i===chat.turns.length-1) reply.append(button("Edit last prompt",edit));
    return [user(t.text),reply];
  });
}
export function link(text,current,action) {
  const b=button(text,action);
  if (current) b.setAttribute("aria-current","true");
  return b;
}

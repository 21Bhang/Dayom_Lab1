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

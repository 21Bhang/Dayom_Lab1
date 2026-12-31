export const letters = ["ɛ","ɔ","ŋ","ɣ","ä","ë","ö","i̱","◌̱"];
export const glyph = key => key.replace("◌","");
export const fits = text => Array.from(text).length <= 1200;
export const clean = text => text.trim().normalize("NFC");
export const submits = e => e.key === "Enter" && !e.shiftKey && !e.isComposing;
export function insert(field,key) {
  field.setRangeText(glyph(key),field.selectionStart,field.selectionEnd,"end");
  field.focus();
  field.dispatchEvent(new Event("input"));
}
export function keyButton(key,field) {
  const button=document.createElement("button");
  button.type="button";
  button.textContent=key;
  if (key === "◌̱") button.setAttribute("aria-label","Add an underline to the preceding letter");
  button.onclick=()=>insert(field,key);
  return button;
}
export function canReplaceDraft(field) {
  if (!field.value.trim() || confirm("Replace your unsent message?")) return true;
  field.focus();
  return false;
}
export function seed(field,text) {
  if (field.value === text || !canReplaceDraft(field)) return;
  field.value=text;
  field.focus();
  field.dispatchEvent(new Event("input"));
}
export function keyboard(e,form) {
  if (submits(e)) {
    e.preventDefault();
    form.requestSubmit();
  }
}
export function bind(field,form,keys) {
  keys.replaceChildren(...letters.map(key=>keyButton(key,field)));
  field.onkeydown=e=>keyboard(e,form);
  for (const card of document.querySelectorAll("[data-seed]"))
    card.onclick=()=>seed(field,card.dataset.seed);
}

export const defaults = Object.freeze({temperature:0,max_tokens:48});
export function number(value) {
  if (typeof value!=="string" || !value.trim()) throw Error("Enter a number.");
  const parsed=Number(value);
  if (!Number.isFinite(parsed)) throw Error("Enter a finite number.");
  return parsed;
}
export function temperature(value) {
  const n=number(value);
  if (!(n>=0 && n<=1)) throw Error("Choose a temperature from 0 to 1.");
  return n;
}
export function tokens(value) {
  const n=number(value);
  if (!Number.isInteger(n) || n<1 || n>96) throw Error("Choose 1–96 tokens.");
  return n;
}
export function read(temp,limit) {
  return {temperature:temperature(temp.value),max_tokens:tokens(limit.value)};
}
export function write(temp,limit,prefs) {
  temp.value=String(prefs.temperature);
  limit.value=String(prefs.max_tokens);
}
export const caption = id => "Nuer GPT "+id;
export const valid = id => ["v4","v5"].includes(id);
export function populate(select,models) {
  const ids = [...new Set(models.map(m=>m?.id).filter(valid))];
  if (!ids.length) throw Error("No supported model.");
  select.replaceChildren(...ids.map(id=>new Option(caption(id),id)));
}
export function bind(dialog,temp,limit,save) {
  dialog.querySelector("form").onsubmit=event=>{
    event.preventDefault();
    save(read(temp,limit));
    dialog.close();
  };
}

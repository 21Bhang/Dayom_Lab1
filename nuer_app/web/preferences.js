export const defaults = Object.freeze({temperature:0,max_tokens:48});
export function number(value) {
  if (typeof value!=="string" || !value.trim()) throw Error("Enter a number.");
  return Number(value);
}

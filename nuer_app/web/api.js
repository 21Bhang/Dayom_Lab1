export const root="/api/v1";
export const catalog=()=>root+"/models";
export const endpoint=()=>root+"/chat";
export function body(model,messages,settings) {
  return JSON.stringify({model,messages,temperature:settings.temperature,max_tokens:settings.max_tokens});
}
export function options(payload,signal) {
  return {method:"POST",headers:{"Content-Type":"application/json"},body:payload,signal};
}
export async function read(response) {
  const data=await response.json();
  if (!response.ok) throw Error(data.error || "Local request failed.");
  return data;
}
export function available(data) {
  if (!Array.isArray(data.models) || !data.models.length) throw Error("No local models.");
  return data.models;
}
export async function discover() {
  return available(await read(await fetch(catalog())));
}

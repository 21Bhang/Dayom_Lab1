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
  let data;
  try {
    data=await response.json();
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw Error("Unreadable local response (HTTP "+response.status+"). Check the server.");
  }
  if (!response.ok) throw Error(typeof data?.error === "string" && data.error
    ? data.error : "Local request failed.");
  return data;
}
export function available(data) {
  if (!Array.isArray(data.models) || !data.models.length) throw Error("No local models.");
  return data.models;
}
export async function discover() {
  return available(await read(await fetch(catalog())));
}
export function validate(data,model) {
  const count = n => Number.isSafeInteger(n) && n >= 0;
  if (data?.model !== model || data?.message?.role !== "assistant" ||
      typeof data.message.content !== "string" ||
      !["stop", "length"].includes(data.finish_reason) ||
      !count(data.usage?.completion_tokens) || !count(data.usage?.omitted_messages) ||
      data.usage.omitted_messages % 2 !== 0 ||
      data.usage.omitted_messages > 30 ||
      (data.usage.total_tokens !== undefined &&
        (!count(data.usage.prompt_tokens) || !count(data.usage.total_tokens) ||
         data.usage.total_tokens !== data.usage.prompt_tokens + data.usage.completion_tokens)))
    throw Error("Unexpected model response.");
  return data;
}
export async function complete(model,messages,settings,signal) {
  const payload=body(model,messages,settings);
  return validate(await read(await fetch(endpoint(),options(payload,signal))),model);
}

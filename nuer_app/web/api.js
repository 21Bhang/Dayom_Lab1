export const root="/api/v1";
export const catalog=()=>root+"/models";
export const endpoint=()=>root+"/chat";
export function body(model,messages,settings) {
  return JSON.stringify({model,messages,temperature:settings.temperature,max_tokens:settings.max_tokens});
}
export function options(payload,signal) {
  return {method:"POST",headers:{"Content-Type":"application/json"},body:payload,signal};
}

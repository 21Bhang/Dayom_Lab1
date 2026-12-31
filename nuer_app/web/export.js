import {history} from "./state.js";
export function format(id) {
  if (id!=="txt" && id!=="json") throw Error("Unsupported format");
  return id;
}
export const filename = (model,id) => "nuer-chat-"+model+"."+format(id);
export const snapshot = chat => ({model:chat.model,messages:history(chat)});
export const speaker = (role,model) => role==="user"?"You":"Nuer GPT "+model;
export function plain(chat) {
  return history(chat).map(m=>speaker(m.role,chat.model)+"\n"+m.content).join("\n\n");
}
export const json = chat => JSON.stringify(snapshot(chat),null,2);
export function serialize(chat,id) {
  if (!chat.turns.length) throw Error("Send a message before exporting.");
  return format(id)==="txt"?plain(chat):json(chat);
}
export const mime = id => (format(id)==="txt"?"text/plain":"application/json")+";charset=utf-8";
export function download(chat,id) {
  const data=new Blob([serialize(chat,id)],{type:mime(id)});
  const link=document.createElement("a");
  link.href=URL.createObjectURL(data);
  try {
    link.download=filename(chat.model,id);
    link.click();
  } catch (error) {
    URL.revokeObjectURL(link.href);
    throw error;
  }
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
}

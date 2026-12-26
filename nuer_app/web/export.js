import {history} from "./state.js";
export function format(id) {
  if (id!=="txt" && id!=="json") throw Error("Unsupported format");
  return id;
}

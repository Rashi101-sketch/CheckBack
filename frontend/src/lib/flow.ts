import type { EventRow } from "./types";

export function shortAction(text: string) {
  return text.replace(/ A fresh test follows by itself\./g, "").trim();
}

/** The server already writes each line in plain words: show the first sentence large, the rest small. */
export function flowMessage(event: EventRow): { title: string; detail?: string } {
  const text = event.text;
  if (event.kind === "verified") return { title: "Proven: the alarm works again", detail: "A fresh test reached its recipient." };
  if (/Old test .*rejected|sequence was already recorded/i.test(text)) return { title: "Old test rejected", detail: "A replayed test proves nothing. A fresh one is needed." };
  const cut = text.indexOf(". ");
  return cut > 0 ? { title: text.slice(0, cut + 1), detail: text.slice(cut + 2) } : { title: text };
}

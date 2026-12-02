import type { EventRow } from "./types";

export function shortAction(text: string) {
  return text
    .replace(/ Recovery testing starts automatically once the device is ready\./g, "")
    .replace(/ An automatic delivery test follows check-in\./g, "")
    .replace(/Automatically test fresh alarm delivery next\./g, "A fresh test is next.")
    .replace(/Enable Mobile radio or simulated Wi-Fi backup\./g, "Turn on mobile or Wi-Fi.")
    .replace(/Restore the simulated area outage or enable Wi-Fi backup\./g, "Restore area service or turn on Wi-Fi.")
    .replace(/Repair the simulated hardware\./g, "Repair the device.")
    .replace(/simulated Wi-Fi backup/gi, "Wi-Fi backup")
    .replace(/simulated hardware/gi, "device hardware")
    .trim();
}

/** Presentation copy only. The original evidence is preserved in the case history and tooltip. */
export function flowMessage(event: EventRow): { title: string; detail?: string } {
  const text = event.text;
  if (event.kind === "verified") return { title: "Protection verified", detail: "A fresh test reached the recipient." };
  if (/Old test .*rejected|sequence was already recorded/i.test(text)) return { title: "Old test rejected", detail: "A fresh test is required." };
  if (/The mobile connection was lost|received a simulated network detach/.test(text)) return { title: "Mobile connection lost", detail: "Checking area service." };
  if (/No active outage was reported/.test(text)) return { title: "No area outage reported" };
  if (/The alarm is inside the manual hexagon outage/.test(text)) return { title: "Inside the simulated outage", detail: "Wi-Fi backup is still available." };
  if (/The alarm checked in over/.test(text)) return { title: /Wi-Fi/.test(text) ? "Wi-Fi check-in received" : "Mobile check-in received",
    detail: /Battery is low/.test(text) ? "Charge the battery to continue." : /Automatic/.test(text) ? "Fresh delivery test next." : "A fresh test is still needed." };
  if (/Automatically requesting a fresh recovery test/.test(text)) return { title: "Fresh test requested", detail: /Wi-Fi/.test(text) ? "Using Wi-Fi backup." : "Using the mobile network." };
  if (/Fresh test transmitted through/.test(text)) return { title: "Test sent", detail: "Waiting for delivery." };
  if (/Fresh alarm test #/.test(text)) return /Battery recovery is still required/.test(text) ?
    { title: "Test received · battery still low" } : /family contact/.test(text) ?
    { title: "Test sent to family", detail: "Waiting for confirmation." } : { title: "Monitoring centre received the test" };
  if (/simulated family contact is acknowledging/.test(text)) return { title: "Family is confirming delivery" };
  if (/The device is starting a connection/.test(text)) return { title: /Wi-Fi/.test(text) ? "Connecting to Wi-Fi" : "Joining the mobile network" };
  if (/Battery charged to 90%/.test(text)) return { title: "Battery restored to 90%", detail: "Fresh delivery test next." };
  if (/Simulated area outage interrupted/.test(text)) return { title: "Area service interrupted", detail: "Device settings are unchanged." };
  if (/Simulated area service restored/.test(text)) return { title: "Area service restored", detail: "Checking the device before reconnecting." };
  if (event.source === "CheckBack rules") return { title: shortAction(text) };
  return { title: shortAction(text)
    .replace(/Mobile radio disabled/g, "Mobile radio off").replace(/Mobile radio enabled/g, "Mobile radio on")
    .replace(/Power switched off/g, "Power off").replace(/Power switched on/g, "Power on")
    .replace(/Wi-Fi backup enabled/g, "Wi-Fi backup on").replace(/Wi-Fi backup disabled/g, "Wi-Fi backup off") };
}

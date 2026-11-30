import { X } from "lucide-react";
import type { Snapshot } from "../lib/types";
import { PhoneLinks } from "./PhoneLinks";

/** The live moment: scan these with two phones before the pitch. */
export function PhonesModal({ s, onClose }: { s: Snapshot; onClose: () => void }) {
  const arthur = s.clients.find((c) => c.spotlight === "B");
  const device = arthur && s.devices.find((d) => d.client_id === arthur.id);
  return (
    <div className="fixed inset-0 z-[1000] grid place-items-center bg-ink/40 p-4" onClick={onClose}>
      <div onClick={(e) => e.stopPropagation()} className="w-full max-w-lg animate-fadeUp rounded-2xl bg-white p-5 shadow-2xl">
        <div className="flex items-start gap-3">
          <div>
            <h2 className="text-lg font-semibold text-ink dark:text-white">Live moment: two phones</h2>
            <p className="mt-1 text-[13px] text-slate-600 dark:text-slate-300">
              Phone 1 becomes <b>Arthur's pendant</b>. Phone 2 becomes his daughter <b>Sam</b>. After the outage, approve the text in
              Arthur's case: Sam gets the restart steps, the pendant is restarted and pressed, and Arthur turns green here.
            </p>
          </div>
          <button onClick={onClose} className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-white/10" aria-label="Close"><X size={18} /></button>
        </div>
        <div className="mt-4">
          {arthur && device ? (
            <PhoneLinks deviceId={device.id} name={arthur.name} contact={arthur.contact_name} family manual={s.manual} />
          ) : (
            <p className="text-sm text-slate-500 dark:text-slate-400">Arthur isn't in this scenario.</p>
          )}
        </div>
      </div>
    </div>
  );
}

import { X } from "lucide-react";
import type { Snapshot } from "../lib/types";

// Day 4 placeholder: the full case view (why, ladder, evidence, actions) lands on Day 5.
export function CaseDrawer({ caseId, s, onClose }: { caseId: number; s: Snapshot; onClose: () => void; onError: (m: string) => void }) {
  const c = s.cases.find((x) => x.id === caseId);
  return (
    <div className="fixed inset-0 z-[1000] flex justify-end bg-ink/30" onClick={onClose}>
      <aside onClick={(e) => e.stopPropagation()} className="h-full w-full max-w-[520px] animate-slideIn bg-white p-4 shadow-2xl">
        <button onClick={onClose} className="float-right rounded-md p-1.5 text-slate-500 hover:bg-slate-100" aria-label="Close">
          <X size={18} />
        </button>
        <h2 className="font-semibold text-ink">Case {caseId}</h2>
        <p className="mt-2 text-sm text-slate-600">{c?.status_label}: {c?.next_action}</p>
      </aside>
    </div>
  );
}

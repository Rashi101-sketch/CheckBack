import { useEffect } from "react";

export function Toast({ message, onDone }: { message: string | null; onDone: () => void }) {
  useEffect(() => {
    if (!message) return;
    const t = window.setTimeout(onDone, 4500);
    return () => window.clearTimeout(t);
  }, [message, onDone]);
  if (!message) return null;
  return (
    <div role="status" className="fixed bottom-4 left-1/2 z-[1200] -translate-x-1/2 animate-fadeUp rounded-lg bg-ink px-4 py-2.5 text-sm text-white shadow-xl">
      {message}
    </div>
  );
}

import { QRCodeSVG } from "qrcode.react";
import { useEffect, useState } from "react";

interface Config {
  phone_base: string;
  phones_on_lan: boolean;
}

let cached: Promise<Config> | null = null;
function config(): Promise<Config> {
  cached ??= fetch("/api/config").then((r) => r.json());
  return cached;
}

/** QR codes that turn a phone into this alarm's pendant, or into its family contact. */
export function PhoneLinks({ deviceId, name, contact, family, manual }: { deviceId: string; name: string; contact: string; family: boolean; manual: string[] }) {
  const [cfg, setCfg] = useState<Config | null>(null);
  useEffect(() => {
    config().then(setCfg).catch(() => setCfg(null));
  }, []);
  if (!cfg) return <div className="text-[13px] text-slate-400">Loading…</div>;
  const links = [
    { label: `${name}'s pendant`, url: `${cfg.phone_base}/pendant/${deviceId}`, on: manual.includes(deviceId) },
    ...(family ? [{ label: contact || "Family contact", url: `${cfg.phone_base}/family/${deviceId}`, on: false }] : []),
  ];
  return (
    <div>
      <div className="flex flex-wrap gap-4">
        {links.map((l) => (
          <a key={l.url} href={l.url} target="_blank" rel="noreferrer" className="group flex w-[150px] flex-col items-center gap-1.5 rounded-xl p-2 text-center ring-1 ring-slate-200 hover:bg-slate-50 dark:ring-white/10 dark:hover:bg-white/5">
            <QRCodeSVG value={l.url} size={120} level="M" />
            <span className="text-[12px] font-medium text-ink dark:text-white">{l.label}</span>
            {l.on && <span className="text-[10px] font-medium text-emerald-700">a phone is playing this</span>}
          </a>
        ))}
      </div>
      <p className="mt-2 text-[11px] text-slate-500 dark:text-slate-400">
        Scan with a phone{cfg.phones_on_lan ? " on the same Wi-Fi as this laptop" : ""}. The pendant page takes over this device from the
        simulation, so a person drives it for real.
      </p>
    </div>
  );
}

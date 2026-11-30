import { Link } from "react-router-dom";
import { Brand } from "../components/Brand";

export default function Placeholder({ title }: { title: string }) {
  return (
    <div className="grid min-h-screen place-items-center bg-ink p-6 text-center text-white">
      <div className="space-y-4">
        <div className="flex justify-center"><Brand /></div>
        <h1 className="text-2xl font-semibold">{title}</h1>
        <p className="text-slate-400">This screen is being built.</p>
        <Link to="/console" className="inline-block rounded-lg bg-brand px-4 py-2 font-medium text-ink">Open the console</Link>
      </div>
    </div>
  );
}

import { ChevronDown, ChevronUp, GripHorizontal, GripVertical, Maximize2, Minimize2 } from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import type { Snapshot } from "../lib/types";
import { ActivityFeed } from "./ActivityFeed";
import { Queue } from "./Queue";

interface Layout {
  width: number;
  split: number;
  queueCollapsed: boolean;
  activityCollapsed: boolean;
}

const DEFAULT: Layout = { width: 420, split: 52, queueCollapsed: false, activityCollapsed: false };
const STORAGE = "checkback.console.panels";
export const clampPanel = (value: number, min: number, max: number) => Math.min(max, Math.max(min, value));

export function useConsoleLayout() {
  const [layout, setLayout] = useState<Layout>(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE) || "null");
      if (!saved) return DEFAULT;
      return {
        width: Number.isFinite(saved.width) ? clampPanel(saved.width, 320, 680) : DEFAULT.width,
        split: Number.isFinite(saved.split) ? clampPanel(saved.split, 22, 78) : DEFAULT.split,
        queueCollapsed: saved.queueCollapsed === true,
        activityCollapsed: saved.activityCollapsed === true,
      };
    } catch { return DEFAULT; }
  });
  useEffect(() => {
    const timer = window.setTimeout(() => {
      try { localStorage.setItem(STORAGE, JSON.stringify(layout)); } catch { /* private browsing */ }
    }, 180);
    return () => window.clearTimeout(timer);
  }, [layout]);
  return { layout, setLayout };
}

export function ResizeHandle({ orientation, value, min, max, onChange, label, className = "", scale, direction = 1 }: {
  orientation: "horizontal" | "vertical";
  value: number; min: number; max: number;
  onChange: (value: number) => void;
  label: string; className?: string;
  scale?: () => number; direction?: number;
}) {
  const drag = useRef<{ coordinate: number; value: number; scale: number } | null>(null);
  const horizontal = orientation === "horizontal";
  const Icon = horizontal ? GripHorizontal : GripVertical;
  return <div role="separator" aria-label={label} aria-orientation={orientation}
    aria-valuemin={min} aria-valuemax={max} aria-valuenow={Math.round(value)} tabIndex={0}
    title={`${label} · drag or use arrow keys`}
    className={`group touch-none select-none items-center justify-center rounded-md text-slate-300 outline-offset-2 hover:bg-slate-200/60 hover:text-slate-500 focus-visible:bg-emerald-50 dark:text-slate-600 dark:hover:bg-white/5 ${horizontal ? "flex h-2.5 cursor-row-resize" : "cursor-col-resize"} ${className}`}
    onPointerDown={(event) => {
      if (event.button !== 0) return;
      event.preventDefault();
      event.currentTarget.setPointerCapture(event.pointerId);
      drag.current = { coordinate: horizontal ? event.clientY : event.clientX, value, scale: Math.max(scale?.() || 1, 0.1) };
    }}
    onPointerMove={(event) => {
      if (!drag.current) return;
      const position = horizontal ? event.clientY : event.clientX;
      onChange(clampPanel(drag.current.value + (position - drag.current.coordinate) * direction / drag.current.scale, min, max));
    }}
    onPointerUp={(event) => {
      drag.current = null;
      if (event.currentTarget.hasPointerCapture(event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId);
    }}
    onPointerCancel={() => { drag.current = null; }} onLostPointerCapture={() => { drag.current = null; }}
    onKeyDown={(event) => {
      const negative = horizontal ? "ArrowUp" : "ArrowLeft";
      const positive = horizontal ? "ArrowDown" : "ArrowRight";
      if (event.key === "Home") { event.preventDefault(); onChange(min); }
      else if (event.key === "End") { event.preventDefault(); onChange(max); }
      else if (event.key === negative || event.key === positive) {
        event.preventDefault();
        const step = horizontal ? 5 : 24;
        onChange(clampPanel(value + (event.key === negative ? -step : step) * direction, min, max));
      }
    }}><Icon size={horizontal ? 18 : 15} aria-hidden="true" /></div>;
}

function PanelActions({ title, collapsed, onCollapse, onExpand }: {
  title: string; collapsed: boolean; onCollapse: () => void; onExpand: () => void;
}) {
  const CollapseIcon = collapsed ? ChevronDown : ChevronUp;
  const button = "grid h-7 w-7 place-items-center rounded-md text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-white/10 dark:hover:text-slate-200";
  return <div className="ml-auto flex shrink-0 items-center gap-0.5">
    <button type="button" aria-label={`${collapsed ? "Show" : "Collapse"} ${title}`} aria-expanded={!collapsed} onClick={onCollapse} title={collapsed ? "Show panel" : "Collapse panel"} className={button}><CollapseIcon size={14} /></button>
    <button type="button" aria-label={`Expand ${title}`} onClick={onExpand} title="Open expanded view" className={button}><Maximize2 size={13} /></button>
  </div>;
}

function ExpandedPanel({ title, children, onClose }: { title: string; children: ReactNode; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const element = dialog.current;
    element?.showModal();
    return () => element?.close();
  }, []);
  return <dialog ref={dialog} aria-label={`${title} expanded view`}
    onCancel={(event) => { event.preventDefault(); onClose(); }}
    onClick={(event) => { if (event.target === event.currentTarget) onClose(); }}
    className="fixed inset-0 m-auto h-[min(850px,calc(100dvh-2rem))] max-h-none w-[min(920px,calc(100vw-2rem))] max-w-none overflow-visible rounded-2xl border-0 bg-transparent p-0 text-slate-800 shadow-2xl backdrop:bg-ink/40 backdrop:backdrop-blur-sm dark:text-slate-200">
    <div className="h-full min-h-0 overflow-hidden rounded-2xl">{children}</div>
  </dialog>;
}

export function ConsolePanels({ s, selected, onSelect, layout, onLayout }: {
  s: Snapshot; selected: number | null; onSelect: (id: number) => void;
  layout: Layout; onLayout: (change: Partial<Layout>) => void;
}) {
  const container = useRef<HTMLDivElement>(null);
  const [expanded, setExpanded] = useState<"queue" | "activity" | null>(null);
  const [showProtected, setShowProtected] = useState(false);
  const rows = layout.queueCollapsed && layout.activityCollapsed ? "48px 10px 48px" :
    layout.queueCollapsed ? "48px 10px minmax(0,1fr)" : layout.activityCollapsed ? "minmax(0,1fr) 10px 48px" :
    `minmax(72px,${layout.split}fr) 10px minmax(72px,${100 - layout.split}fr)`;
  const close = () => setExpanded(null);
  const openCase = (id: number) => { setExpanded(null); onSelect(id); };
  const restore = <button type="button" autoFocus onClick={close} aria-label="Restore panel to sidebar" title="Back to sidebar"
    className="ml-auto grid h-8 w-8 shrink-0 place-items-center rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-white/10"><Minimize2 size={16} /></button>;
  return <>
    <div ref={container} className="grid h-full min-h-0 content-start" style={{ gridTemplateRows: rows }}>
      <Queue s={s} selected={selected} onSelect={onSelect} collapsed={layout.queueCollapsed}
        showDone={showProtected} onToggleDone={() => setShowProtected(!showProtected)}
        controls={<PanelActions title="recovery queue" collapsed={layout.queueCollapsed} onCollapse={() => onLayout({ queueCollapsed: !layout.queueCollapsed })} onExpand={() => setExpanded("queue")} />} />
      {!layout.queueCollapsed && !layout.activityCollapsed ? <ResizeHandle orientation="horizontal" value={layout.split} min={22} max={78}
        label="Resize recovery queue and activity panels" scale={() => (container.current?.clientHeight || 500) / 100} onChange={(split) => onLayout({ split })} /> : <div />}
      <ActivityFeed events={s.events} onCase={onSelect} collapsed={layout.activityCollapsed}
        controls={<PanelActions title="activity feed" collapsed={layout.activityCollapsed} onCollapse={() => onLayout({ activityCollapsed: !layout.activityCollapsed })} onExpand={() => setExpanded("activity")} />} />
    </div>
    {expanded && <ExpandedPanel title={expanded === "queue" ? "Recovery queue" : "What's happening"} onClose={close}>
      {expanded === "queue" ? <Queue s={s} selected={selected} onSelect={openCase} controls={restore}
        showDone={showProtected} onToggleDone={() => setShowProtected(!showProtected)} /> :
        <ActivityFeed events={s.events} onCase={openCase} limit={200} controls={restore} expanded />}
    </ExpandedPanel>}
  </>;
}

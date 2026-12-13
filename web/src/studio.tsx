import React, { createContext, useContext, useEffect, useRef } from 'react';
import { X } from 'lucide-react';

export type Dict = Record<string, any>;
export interface Project extends Dict {
  id: string;
  title: string;
  status: string;
  version: number;
}
export interface Bootstrap {
  transcription?: boolean;
  name: string;
  projects: Project[];
  providers: Dict[];
  assets: Dict[];
  styles: Dict[];
  brands: Dict[];
  settings: Dict;
  stats: Dict;
}
export const blank: Bootstrap = {
  name: 'ReelForge AI',
  projects: [],
  providers: [],
  assets: [],
  styles: [],
  brands: [],
  settings: {},
  stats: {},
};
export const Studio = createContext({
  data: blank,
  he: false,
  route: 'studio',
  ready: false,
  refresh: async () => {},
  notify: (_msg: string) => {},
  run: async (_job: () => Promise<void>) => {},
  busy: false,
  go: (_path: string) => {},
  theme: 'dark',
  toggleTheme: () => {},
  toggleLanguage: () => {},
});
export const useStudio = () => useContext(Studio);
export function useText() {
  const { he } = useStudio();
  return (en: string, hebrew: string) => (he ? hebrew : en);
}
export async function api(endpoint: string, method = 'GET', data?: unknown): Promise<any> {
  const init: RequestInit = { method, headers: { Accept: 'application/json' } };
  if (data instanceof Blob) {
    init.body = data;
    init.headers = { 'Content-Type': 'application/octet-stream' };
  } else if (data !== undefined) {
    init.body = JSON.stringify(data);
    init.headers = { 'Content-Type': 'application/json' };
  }
  const res = await fetch('/api/' + endpoint, init);
  if (!res.ok) {
    let reason = res.statusText;
    try {
      const json = await res.json();
      const error = json.detail || json.error || json.message;
      reason = typeof error === 'string' ? error : JSON.stringify(error) || reason;
    } catch {}
    throw new Error(reason || String(res.status));
  }
  return res.status === 204 ? null : res.json();
}
export const active = (p: Project) =>
  [
    'queued',
    'pending',
    'running',
    'processing',
    'rendering',
    'planning',
    'cancelling',
    'cancel_requested',
  ].includes(p.status);
export function progress(p: Project) {
  const value = Number(p.progress) || 0;
  return Math.floor(Math.min(100, Math.max(0, value)));
}
export const fileTime = (s: number) =>
  Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0');
export const safeMedia = (s: unknown) =>
  typeof s === 'string' && s.startsWith('/') && !s.startsWith('//') && !s.includes('\\') ? s : undefined;
export function getStored(key: string, fallback: string) {
  try {
    return localStorage.getItem('rf.' + key) ?? fallback;
  } catch {
    return fallback;
  }
}
export function store(key: string, value: string) {
  try {
    localStorage.setItem('rf.' + key, value);
  } catch {}
}
export function Field({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <label className="field">
      <span>{title}</span>
      {children}
    </label>
  );
}
export function Modal({
  title,
  children,
  close,
  wide = false,
}: {
  title: string;
  children: React.ReactNode;
  close: () => void;
  wide?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const t = useText();
  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);
  return (
    <dialog
      className={'modal ' + (wide ? 'wide' : '')}
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) {
          const b = ref.current.getBoundingClientRect();
          if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom)
            close();
        }
      }}
    >
      <div className="section-head">
        <h2>{title}</h2>
        <button className="icon" type="button" onClick={close} aria-label={t('Close', 'סגירה')}>
          <X size={19} />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function PageHead({
  title,
  sub,
  children,
}: {
  title: string;
  sub?: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="pagehead">
      <div>
        <h1>{title}</h1>
        {sub && <p>{sub}</p>}
      </div>
      {children}
    </div>
  );
}
export function Badge({ status }: { status: string }) {
  const { he } = useStudio();
  const map: Record<string, string> = {
    completed: 'הושלם',
    queued: 'בתור',
    running: 'בהפקה',
    review: 'נדרשת בדיקה',
    failed: 'נכשל',
    cancelled: 'בוטל',
    draft: 'טיוטה',
    ready: 'מוכן',
    edited: 'נערך',
  };
  return (
    <span className={'badge ' + status}>{he ? map[status] || status : status?.replaceAll('_', ' ')}</span>
  );
}
export const presets = [
  'Dark Cinematic',
  'Luxury Documentary',
  'Viral Interesting Facts',
  'Science and Space',
  'Historical Documentary',
  'Motivational',
  'Psychological Storytelling',
  'Premium Technology',
  'Business Documentary',
  'High-Energy Social Media',
  'Minimalist Motion Graphics',
  'Educational Explainer',
  'Product Advertisement',
  'Hebrew Commercial',
  'Faceless Storytelling',
  'Mystery and Suspense',
  'Futuristic Technology',
  'Animated Infographics',
];
export const samplePrompt =
  'Create a cinematic, 30-second reel about what would happen if Earth suddenly stopped rotating.';
export function trackChange<T>(value: T, past: T[], max = 30) {
  return [...past.slice(-max + 1), value];
}

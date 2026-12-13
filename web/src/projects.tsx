import { useState, useEffect, useRef, useCallback } from 'react';
import { Recording } from './recording';
import {
  FolderOpen,
  Clapperboard,
  Search,
  Upload,
  Plus,
  Film,
  ChevronRight,
  Download,
  Copy,
  Trash2,
  Undo2,
  Redo2,
  Play,
  History,
  Save,
  Sparkles,
  RefreshCw,
  ArrowLeft,
  Scissors,
  LoaderCircle,
  AlertTriangle,
} from 'lucide-react';
import {
  api,
  useText,
  useStudio,
  PageHead,
  Field,
  Modal,
  active,
  progress,
  Badge,
  Dict,
  Project,
  fileTime,
  safeMedia,
  trackChange,
} from './studio';
function SceneLayers({
  scene,
  edit,
  first,
}: {
  scene: Dict;
  edit: (changes: Dict) => void;
  first: boolean;
}) {
  const { data } = useStudio(),
    t = useText();
  const layers = data.assets.filter((a) =>
    ['logo', 'image', 'product', 'footage', 'video'].includes(a.kind),
  );
  const background = data.assets.find((a) => a.id === scene.asset_id);
  const points: Dict[] = scene.keyframes || [];
  const updatePoint = (index: number, change: Dict) =>
    edit({ keyframes: points.map((pt, i) => (i === index ? { ...pt, ...change } : pt)) });
  const addPoint = () => {
    const last = points[points.length - 1];
    const start = scene.layout === 'logo' ? { x: 0.76, y: 0.05 } : { x: 0.57, y: 0.35 };
    edit({
      keyframes: [
        ...points,
        last ? { ...last, t: Math.min(scene.duration, last.t + 1) } : { ...start, t: 0 },
      ],
    });
  };
  const transitions = [
    'cut',
    'hard cut',
    'match cut',
    'cut on motion',
    'cut on action',
    'cut on beat',
    'dissolve',
    'cross dissolve',
    'whip',
    'blur',
    'flash',
    'mask',
    'push',
    'zoom',
    'shape match',
    'wipe',
    'fade',
    'dip',
    'none',
  ];
  return (
    <>
      <div className="form-grid">
        {!first && (
          <Field title={t('Transition in', 'מעבר כניסה')}>
            <select
              value={scene.transition || 'cut'}
              onChange={(e) => edit({ transition: e.target.value })}
            >
              {transitions.map((v) => (
                <option value={v} key={v}>
                  {v[0].toUpperCase() + v.slice(1)}
                </option>
              ))}
            </select>
          </Field>
        )}
        <Field title={t('Color and effects', 'צבע ואפקטים')}>
          <select value={scene.look || 'clean'} onChange={(e) => edit({ look: e.target.value })}>
            {['clean', 'film', 'noir', 'warm', 'cool', 'vignette', 'motion blur', 'bloom'].map((v) => (
              <option key={v} value={v}>
                {v[0].toUpperCase() + v.slice(1)}
              </option>
            ))}
          </select>
        </Field>
        {(['video', 'footage'].includes(background?.kind) ||
          (!background && scene.asset_path && /\.(mp4|webm|mov)$/i.test(scene.asset_path))) && (
          <>
            <Field title={t('Trim start (s)', 'נקודת התחלה בשניות')}>
              <input
                type="number"
                min={0}
                max={background?.metadata?.duration || 3600}
                step=".1"
                value={scene.trim_start ?? 0}
                onChange={(e) => edit({ trim_start: Number(e.target.value) })}
              />
            </Field>
            <Field title={t('Playback speed', 'מהירות הפעלה')}>
              <input
                type="number"
                min=".2"
                max="4"
                step=".1"
                value={scene.speed ?? 1}
                onChange={(e) => edit({ speed: Number(e.target.value) })}
              />
            </Field>
            <Field title={t('Original audio', 'שמע מקורי')}>
              <input type="range" min="0" max="1" step=".01" value={scene.source_volume ?? 0}
                onChange={(e) => edit({ source_volume:Number(e.target.value) })} />
            </Field>
            {scene.source_volume > 0 && (
              <>
                {!first && <Field title={t('J-cut · audio lead (s)', 'הקדמת שמע (שניות)')}>
                  <input type="number" min="0" max="10" step=".05" value={scene.audio_lead ?? 0}
                    onChange={(e) => edit({audio_lead:Number(e.target.value)})} />
                </Field>}
                <Field title={t('L-cut · audio tail (s)', 'הארכת שמע (שניות)')}>
                  <input type="number" min="0" max="10" step=".05" value={scene.audio_tail ?? 0}
                    onChange={(e) => edit({audio_tail:Number(e.target.value)})} />
                </Field>
                <small className="hint">{t('The lead uses audio before the trim point. Both ends stay inside the project.',
                  'הקדמת השמע משתמשת בחומר שלפני נקודת ההתחלה. השמע נשאר בגבולות הפרויקט.')}</small>
              </>
            )}
          </>
        )}
        <Field title={t('Hold last picture (s)', 'הקפאת תמונה בסוף (שניות)')}>
          <input type="number" min="0" max={scene.duration} step=".1" value={scene.freeze_tail ?? 0}
            onChange={(e) => edit({ freeze_tail:Number(e.target.value) })} />
        </Field>
      </div>
      {scene.transition === 'cut on beat' && (
        <p className="hint">{t('Use a music track to snap this cut to a nearby beat when the narration allows.',
          'בחרו רצועת מוזיקה כדי לסנכרן את החיתוך עם פעימה סמוכה כשיש מרווח בקריינות.')}</p>
      )}
      {layers.length > 0 ? (
        <div className="form-grid">
          <Field title={t('Overlay asset', 'שכבת מדיה')}>
            <select
              value={scene.overlay_id || ''}
              onChange={(e) => {
                const asset = layers.find((a) => a.id === e.target.value);
                edit({
                  overlay_id: e.target.value || null,
                  layout: asset?.kind === 'logo' ? 'logo' : 'pip',
                });
              }}
            >
              <option value="">{t('No overlay', 'ללא שכבה')}</option>
              {layers.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name}
                </option>
              ))}
            </select>
          </Field>
          {scene.overlay_id && (
            <>
              <Field title={t('Layout', 'פריסה')}>
                <select value={scene.layout || 'pip'} onChange={(e) => edit({ layout: e.target.value })}>
                  <option value="pip">{t('Picture in picture', 'תמונה בתוך תמונה')}</option>
                  <option value="split">{t('Split screen', 'מסך מפוצל')}</option>
                  <option value="logo">{t('Logo', 'לוגו')}</option>
                </select>
              </Field>
              {scene.layout !== 'split' && (
                <>
                  <Field title={t('Opacity', 'אטימות')}>
                    <input
                      type="range"
                      min="0"
                      max="1"
                      step=".01"
                      value={scene.opacity ?? 1}
                      onChange={(e) => edit({ opacity: Number(e.target.value) })}
                    />
                  </Field>
                  <Field title={t('Overlay width', 'רוחב שכבה')}>
                    <input
                      type="range"
                      min=".05"
                      max="1"
                      step=".01"
                      value={scene.overlay_width ?? (scene.layout === 'logo' ? 0.18 : 0.35)}
                      onChange={(e) => edit({ overlay_width: Number(e.target.value) })}
                    />
                  </Field>
                </>
              )}
            </>
          )}
        </div>
      ) : (
        <p className="hint">
          {t(
            'Upload an image or footage to use overlays and split screens.',
            'להוספת שכבות או מסך מפוצל, העלו תמונה או קטע וידאו.',
          )}
        </p>
      )}
      {scene.overlay_id && scene.layout !== 'split' && (
        <>
          <div className="section-head">
            <h3>{t('Overlay keyframes', 'נקודות מפתח לשכבה')}</h3>
            <button
              className="text-btn"
              onClick={addPoint}
              disabled={points.length >= 12 || points[points.length - 1]?.t >= scene.duration}
            >
              <Plus size={15} />
              {t('Add point', 'הוספת נקודה')}
            </button>
          </div>
          {points.map((pt, i) => (
            <div className="keyframe" key={i}>
              <Field title={t('Time (s)', 'זמן בשניות')}>
                <input
                  type="number"
                  min={0}
                  max={scene.duration}
                  step=".01"
                  value={pt.t}
                  onChange={(e) => updatePoint(i, { t: Number(e.target.value) })}
                />
              </Field>
              {['x', 'y'].map((axis) => (
                <Field key={axis} title={axis.toUpperCase() + ' %'}>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    step="1"
                    value={Math.round(pt[axis] * 100)}
                    onChange={(e) => updatePoint(i, { [axis]: Number(e.target.value) / 100 })}
                  />
                </Field>
              ))}
              <button
                className="icon"
                aria-label={t('Delete point', 'מחיקת נקודה')}
                onClick={() => edit({ keyframes: points.filter((_, j) => j !== i) })}
              >
                <Trash2 size={15} />
              </button>
              <Field title={t('Scale %', 'גודל %')}>
                <input type="number" min="10" max="200" step="1" value={Math.round((pt.scale ?? 1)*100)}
                  onChange={(e) => updatePoint(i, { scale:Number(e.target.value)/100 })} />
              </Field>
              <Field title={t('Opacity %', 'אטימות %')}>
                <input type="number" min="0" max="100" step="1" value={Math.round((pt.opacity ?? 1)*100)}
                  onChange={(e) => updatePoint(i, { opacity:Number(e.target.value)/100 })} />
              </Field>
            </div>
          ))}
        </>
      )}
    </>
  );
}
function ReviewPanel({ quality, review }: { quality: Dict; review?: Dict }) {
  const t = useText();
  return (
    <section className="panel logs">
      <details open={!quality.passed}>
        <summary>
          {t('Quality review', 'בקרת איכות')}{' '}
          <span>
            {quality.passed
              ? t('Technical checks passed', 'הבדיקות הטכניות עברו')
              : t('Review required', 'נדרשת בדיקה')}
          </span>
        </summary>
        <div className="stack review">
          <p>
            {quality.width} × {quality.height} · {quality.fps} FPS · {quality.video} / {quality.audio} ·{' '}
            {Number(quality.duration).toFixed(1)}s
          </p>
          <p>
            {t('Peak', 'שיא')} {quality.peak_dbfs} dBFS · {quality.sampled_frames}{' '}
            {t('frames sampled', 'דגימות תמונה')} · {quality.words} {t('timed words', 'מילים מתוזמנות')}
          </p>
          {quality.integrated_lufs != null && (
            <p dir="ltr">{quality.integrated_lufs} LUFS · {quality.true_peak_dbtp} dBTP · {quality.loudness_range_lu} LU</p>
          )}
          {quality.mix?.missing_source_audio?.length > 0 && (
            <p>{t('No source audio in scenes ', 'אין שמע מקורי בסצנות ')}{quality.mix.missing_source_audio.join(', ')}</p>
          )}
          {quality.mix?.beat_cuts?.map((cut: Dict) => (
            <small key={cut.scene}>{t('Scene ', 'סצנה ')}{cut.scene} · {cut.matched
              ? t('On beat at frame ', 'סנכרון בפעימה בפריים ') + cut.frame
              : t('Original timing retained', 'תזמון מקורי נשמר')}</small>
          ))}
          {quality.mix?.source_edits?.map((cut:Dict) => (
            <small key={cut.scene}>{t('Scene ', 'סצנה ')}{cut.scene} · J {cut.lead.toFixed(2)}s · L {cut.tail.toFixed(2)}s</small>
          ))}
          {quality.issues?.map((issue: string, i: number) => (
            <p key={i} className="error">
              {issue}
            </p>
          ))}
          {review && (
            <>
              <h3>
                {t('Creative review', 'ביקורת יצירתית')}{' '}
                {review.status === 'reviewed' && <span>{review.overall_score}/100</span>}
              </h3>
              <p dir="auto">{review.summary}</p>
              {review.issues?.map((issue: Dict, i: number) => (
                <div className="measure" key={i}>
                  <small>
                    {fileTime(issue.timestamp)} · {issue.severity}
                  </small>
                  <strong dir="auto">{issue.problem}</strong>
                  <p dir="auto">{issue.fix}</p>
                </div>
              ))}
              {review.scope && <small>{review.scope}</small>}
            </>
          )}
        </div>
      </details>
    </section>
  );
}
function Costs({ cost }: { cost: Dict }) {
  const t = useText();
  const usd = (amount: unknown) =>
    typeof amount === 'number'
      ? '$' + amount.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 5 })
      : t('Unknown', 'לא ידוע');
  return (
    <section className="panel logs">
      <details open={cost.estimated_usd > 0 && cost.calculated_usd === 0}>
        <summary>
          {t('Production cost', 'עלות הפקה')}{' '}
          <span>{usd(cost.calculated_usd || cost.estimated_usd || cost.confirmed_usd)}</span>
        </summary>
        <div className="activity">
          <div>
            <span>{t('Estimated', 'הערכה')}</span>
            <strong>{usd(cost.estimated_usd)}</strong>
          </div>
          <div>
            <span>{t('Reserved', 'שוריין')}</span>
            <strong>{usd(cost.reserved_usd)}</strong>
          </div>
          <div>
            <span>{t('Calculated usage', 'שימוש מחושב')}</span>
            <strong>{usd(cost.calculated_usd)}</strong>
          </div>
          {typeof cost.display_ils === 'number' && (
            <div>
              <span>{t('Calculated in ILS', 'שימוש בשקלים')}</span>
              <strong>₪{cost.display_ils.toFixed(2)}</strong>
            </div>
          )}
          <div>
            <span>{t('Confirmed by provider', 'אישור הספק')}</span>
            <strong>{usd(cost.confirmed_usd)}</strong>
          </div>
        </div>
      </details>
    </section>
  );
}
export function ProjectRows({ items }: { items: Project[] }) {
  const { he } = useStudio(),
    t = useText();
  return (
    <div className="project-list">
      {items.length ? (
        items.map((p) => (
          <a key={p.id} className="project-row" href={'#/projects/' + p.id}>
            <div className="project-thumb">
              {safeMedia(p.thumbnail_url) ? <img src={p.thumbnail_url} alt="" /> : <Film size={20} />}
            </div>
            <div className="row-title">
              <strong dir="auto">{p.title}</strong>
              <small>
                {p.mode || ''}{' '}
                {p.created_at &&
                  '· ' +
                    new Date(p.created_at).toLocaleDateString(he ? 'he-IL' : 'en-US', {
                      month: 'short',
                      day: 'numeric',
                    })}
              </small>
            </div>
            <Badge status={p.status} />
            <ChevronRight size={15} />
          </a>
        ))
      ) : (
        <div className="empty">
          <span className="empty-icon">
            <FolderOpen size={20} />
          </span>
          <div>
            <strong>{t('No projects here yet', 'עדיין אין פרויקטים')}</strong>
            <p>{t('Your generated reels will appear here.', 'הסרטונים שתיצרו יופיעו כאן.')}</p>
          </div>
        </div>
      )}
    </div>
  );
}
export function Projects() {
  const { data, run, busy, go, refresh } = useStudio(),
    t = useText(),
    [query, setQuery] = useState(''),
    [filter, setFilter] = useState('all'),
    [sort, setSort] = useState('new');
  const filtered = data.projects
    .filter(
      (p) =>
        p.title.toLowerCase().includes(query.toLowerCase()) &&
        (filter === 'all' || (filter === 'active' ? active(p) : p.status === filter)),
    )
    .sort((a, b) =>
      sort === 'az'
        ? a.title.localeCompare(b.title)
        : (a.created_at || '').localeCompare(b.created_at || '') * (sort === 'new' ? -1 : 1),
    );
  const input = useRef<HTMLInputElement>(null);
  return (
    <>
      <PageHead
        title={t('Projects', 'פרויקטים')}
        sub={t(
          'Reopen a production, revise its timeline, or export a cut.',
          'פתיחת הפקה, עריכת ציר הזמן וייצוא הסרטון.',
        )}
      >
        <div className="actions">
          <input
            type="file"
            accept=".zip"
            hidden
            ref={input}
            onChange={(e) => {
              const f = e.target.files?.[0];
              e.target.value = '';
              if (f)
                void run(async () => {
                  const p = await api('import', 'POST', f);
                  await refresh();
                  go('projects/' + p.id);
                });
            }}
          />
          <button className="btn" disabled={busy} onClick={() => input.current?.click()}>
            <Upload size={15} />
            {t('Import archive', 'ייבוא ארכיון')}
          </button>
          <a className="btn primary" href="#/studio">
            <Plus size={16} />
            {t('New project', 'פרויקט חדש')}
          </a>
        </div>
      </PageHead>
      <div className="filters">
        <label className="search">
          <Search size={16} />
          <input
            placeholder={t('Search projects…', 'חיפוש פרויקטים…')}
            aria-label={t('Search projects', 'חיפוש פרויקטים')}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </label>
        <select
          aria-label={t('Filter projects', 'סינון פרויקטים')}
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        >
          <option value="all">{t('All statuses', 'כל המצבים')}</option>
          <option value="active">{t('In production', 'בהפקה')}</option>
          {Array.from(new Set(data.projects.filter((p) => !active(p)).map((p) => p.status))).map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
        <select aria-label={t('Sort', 'מיון')} value={sort} onChange={(e) => setSort(e.target.value)}>
          <option value="new">{t('Newest first', 'חדשים תחילה')}</option>
          <option value="old">{t('Oldest first', 'ישנים תחילה')}</option>
          <option value="az">{t('Title A–Z', 'לפי שם')}</option>
        </select>
      </div>
      {data.projects.length > 0 && !filtered.length ? (
        <p className="empty">{t('No matching projects.', 'לא נמצאו פרויקטים מתאימים.')}</p>
      ) : (
        <ProjectRows items={filtered} />
      )}
    </>
  );
}
export function Editor({ id }: { id: string }) {
  const { run, busy, refresh, go, notify, data } = useStudio(),
    t = useText();
  const [p, setP] = useState<Project | null>(null),
    [error, setError] = useState(''),
    [draft, setDraft] = useState<Dict | null>(null),
    [title, setTitle] = useState(''),
    [selected, setSelected] = useState(0),
    [instruction, setInstruction] = useState(''),
    [dialog, setDialog] = useState(''),
    [dirty, setDirty] = useState(false);
  const [past, setPast] = useState<Dict[]>([]),
    [future, setFuture] = useState<Dict[]>([]),
    vid = useRef<HTMLVideoElement>(null),
    [tab, setTab] = useState('scene');
  const endpoint = 'projects/' + encodeURIComponent(id);
  const applyData = useCallback((project: Project, reset: boolean) => {
    setP(project);
    setError('');
    if (reset) {
      setDraft(project.timeline || null);
      setTitle(project.title);
      setDirty(false);
      setPast([]);
      setFuture([]);
      setSelected((n) => Math.min(n, Math.max(0, (project.timeline?.scenes?.length || 1) - 1)));
    }
  }, []);
  const get = useCallback(
    async (reset = true) => {
      const project = await api(endpoint);
      applyData(project, reset);
    },
    [endpoint, applyData],
  );
  useEffect(() => {
    let live = true;
    api(endpoint)
      .then((v) => {
        if (live) applyData(v, true);
      })
      .catch((e) => {
        if (live) setError(e.message);
      });
    return () => {
      live = false;
    };
  }, [endpoint, applyData]);
  const running = p ? active(p) : false;
  useEffect(() => {
    if (!running) return;
    let live = true,
      waiting = false;
    const tid = setInterval(async () => {
      if (waiting) return;
      waiting = true;
      try {
        const next = await api(endpoint);
        if (live) {
          applyData(next, !active(next));
          if (!active(next)) await refresh();
        }
      } catch (e) {
        if (live) setError(String(e));
      } finally {
        waiting = false;
      }
    }, 1300);
    return () => {
      live = false;
      clearInterval(tid);
    };
  }, [running, endpoint, applyData, refresh]);
  useEffect(() => {
    if (!dirty) return;
    const block = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = '';
    };
    window.addEventListener('beforeunload', block);
    return () => window.removeEventListener('beforeunload', block);
  }, [dirty]);
  const edit = (next: Dict) => {
    if (draft) setPast((arr) => trackChange(draft, arr));
    setFuture([]);
    setDraft(next);
    setDirty(true);
  };
  const undo = () => {
    if (!past.length || !draft) return;
    setFuture((arr) => [draft, ...arr]);
    setDraft(past[past.length - 1]);
    setSelected((i) => Math.min(i, past[past.length - 1].scenes.length - 1));
    setPast((arr) => arr.slice(0, -1));
    setDirty(true);
  };
  const redo = () => {
    if (!future.length || !draft) return;
    setPast((arr) => trackChange(draft, arr));
    setDraft(future[0]);
    setSelected((i) => Math.min(i, future[0].scenes.length - 1));
    setFuture((arr) => arr.slice(1));
    setDirty(true);
  };
  const persist = async () => {
    if (dirty && draft) {
      const saved = await api(endpoint, 'PATCH', { timeline: draft, title, base_version: p?.version });
      applyData(saved, true);
      await refresh();
    }
  };
  const action = (actionName: string, body: Dict = {}, save = false) =>
    run(async () => {
      if (save) await persist();
      const result = await api(endpoint + '/' + actionName, 'POST', body);
      await refresh();
      setDialog('');
      if (actionName === 'duplicate' && result?.id) {
        go('projects/' + result.id);
        return;
      }
      await get();
      if (actionName === 'revision') setInstruction('');
    });
  if (!p)
    return (
      <div className="empty">
        <div>
          {error || t('Opening project…', 'פותח פרויקט…')}
          {error && (
            <button className="btn" onClick={() => void run(() => get())}>
              {t('Retry', 'ניסיון נוסף')}
            </button>
          )}
        </div>
      </div>
    );
  const scenes: Dict[] = draft?.scenes || [],
    scene = scenes[selected],
    times: number[] = [];
  let length = 0;
  scenes.forEach((s) => {
    times.push(length);
    length += Number(s.duration) || 0;
  });
  const sceneEdit = (value: Dict) => {
    if (!draft) return;
    edit({ ...draft, scenes: scenes.map((s, i) => (i === selected ? { ...s, ...value } : s)) });
  };
  const pickScene = (i: number) => {
    setSelected(i);
      if (vid.current) vid.current.currentTime = (!p.video_url && p.preview_quality?.scenes?.[i]?.start) || times[i] || 0;
  };
  const arrange = (operation: 'earlier' | 'later' | 'insert' | 'remove') => {
    if (!draft || !scene) return;
    const next = [...scenes];
    let focus = selected;
    if (operation === 'insert') {
      focus++;
      next.splice(focus, 0, {
        id: crypto.randomUUID(), title:'', narration:'', visual:'spectrum', duration: Math.min(4,180-length),
        asset_id:null, voice_id:null, sfx_id:null, transition:'cut',
      });
    } else if (operation === 'remove') {
      next.splice(selected, 1);
      focus = Math.min(selected, next.length - 1);
    } else {
      focus += operation === 'earlier' ? -1 : 1;
      next.splice(selected, 1);
      next.splice(focus, 0, scene);
    }
    setSelected(focus);
    edit({...draft, scenes:next, duration: Math.max(2,next.reduce((d,s) => d + Number(s.duration),0))});
  };
  return (
    <>
      <a className="backlink" href="#/projects">
        <ArrowLeft size={15} />
        {t('Projects', 'פרויקטים')}
      </a>
      <PageHead title={p.title}>
        <div className="actions">
          <Badge status={p.status} />
          <button
            className="btn"
            onClick={() => {
              setTitle(p.title);
              setDialog('manage');
            }}
          >
            {t('Manage project', 'ניהול פרויקט')}
          </button>
        </div>
      </PageHead>
      {error && <p className="error">{error}</p>}
      {p.error && (
        <p className="error">
          <AlertTriangle size={16} />
          {p.error}
        </p>
      )}
      {running && (
        <section className="panel progress-card">
          <div className="section-head">
            <h2>
              <LoaderCircle className="spin" size={19} />
              {p.stage || t('In production', 'בהפקה')}
            </h2>
            <b>{progress(p)}%</b>
          </div>
          <progress max="100" value={progress(p)} />
          <div className="section-head">
            <small>{t('Live worker progress', 'התקדמות בפועל')}</small>
            <button className="text-btn" disabled={busy} onClick={() => action('cancel')}>
              {t('Cancel production', 'ביטול הפקה')}
            </button>
          </div>
        </section>
      )}
      <div className="editor-grid">
        <section className="panel preview-panel">
          <div className="section-head">
            <h2>
              <Play size={16} />
              {t('Preview', 'תצוגה מקדימה')}
            </h2>
            {!p.video_url && p.preview_quality ? (
              <small>{t('Draft', 'טיוטה')} · {p.preview_quality.width} × {p.preview_quality.height}</small>
            ) : draft && (
              <small>
                {draft.width} × {draft.height}
              </small>
            )}
          </div>
          {safeMedia(p.video_url || p.preview_url) ? (
            <video
              key={(p.video_url || p.preview_url) + p.version}
              className="project-video"
              controls
              playsInline
              ref={vid}
              poster={safeMedia(p.thumbnail_url)}
              src={safeMedia(p.video_url || p.preview_url)}
            />
          ) : (
            <div className="video-empty">
              <Clapperboard size={32} />
              <p>{t('The rendered preview will appear here.', 'כאן תופיע התצוגה לאחר הרינדור.')}</p>
            </div>
          )}
          {Array.isArray(draft?.sources) && draft.sources.some((s: Dict) => s?.provider === 'Pexels') && (
            <a className="backlink" href="https://www.pexels.com/" target="_blank" rel="noreferrer">
              {t('Footage provided by Pexels', 'חומרי צילום באדיבות Pexels')}
            </a>
          )}
          <div className="preview-files">
            {scenes.length > 0 && (dirty || (!p.video_url && !p.preview_url)) && (
              <button className="btn" disabled={running || busy} onClick={() => action('preview', {}, true)}>
                <Play size={15} /> {t('Save & preview', 'שמירה ותצוגה מקדימה')}
              </button>
            )}
            {safeMedia(p.video_url) && (
              <a className="btn primary" href={safeMedia(p.video_url)} download>
                <Download size={15} /> MP4
              </a>
            )}
            {draft?.scenes?.length > 0 && (
              <a className="btn" href={'/api/' + endpoint + '/archive'} download>
                <Download size={15} />
                {t('Project archive', 'ארכיון פרויקט')}
              </a>
            )}
          </div>
        </section>
        <div className="editor-right">
          {draft && scene ? (
            <section className="panel cut-panel">
              <div className="section-head">
                <h2>
                  <Scissors size={18} />
                  {t('Timeline', 'ציר זמן')}
                </h2>
                <div className="actions">
                  <button
                    className="icon"
                    aria-label={t('Undo', 'ביטול שינוי')}
                    onClick={undo}
                    disabled={!past.length || running}
                  >
                    <Undo2 size={16} />
                  </button>
                  <button
                    className="icon"
                    aria-label={t('Redo', 'ביצוע חוזר')}
                    onClick={redo}
                    disabled={!future.length || running}
                  >
                    <Redo2 size={16} />
                  </button>
                  <small>{fileTime(length)}</small>
                </div>
              </div>
              <div className="timeline" aria-label={t('Select a scene', 'בחירת סצנה')}>
                {scenes.map((s, i) => (
                  <button
                    title={s.title}
                    className={i === selected ? 'selected' : ''}
                    key={s.id || i}
                    style={{ flex: Math.max(1, Number(s.duration) || 1) }}
                    onClick={() => pickScene(i)}
                  >
                    {safeMedia(s.thumbnail_url) && <img src={safeMedia(s.thumbnail_url)} alt="" />}
                    <span>{String(i + 1).padStart(2, '0')}</span>
                    <b>{s.title}</b>
                  </button>
                ))}
              </div>
              <div className="tabs" role="tablist">
                {[
                  ['scene', t('Scene', 'סצנה')],
                  ['layers', t('Layers & effects', 'שכבות ואפקטים')],
                  ['mix', t('Sound & captions', 'צליל וכתוביות')],
                  ['revision', t('Revision chat', 'בקשת שינויים')],
                ].map(([v, l]) => (
                  <button
                    role="tab"
                    aria-selected={v === tab}
                    className={v === tab ? 'on' : ''}
                    onClick={() => setTab(v)}
                    key={v}
                  >
                    {l}
                  </button>
                ))}
              </div>
              <fieldset className="tab-content" disabled={running || busy}>
                {tab === 'scene' ? (
                  <>
                    <div className="scene-tools">
                      <button className="text-btn" disabled={selected===0} onClick={() => arrange('earlier')}>
                        {t('Move earlier', 'הקדמה')}
                      </button>
                      <button className="text-btn" disabled={selected===scenes.length-1} onClick={() => arrange('later')}>
                        {t('Move later', 'דחייה')}
                      </button>
                      <button className="text-btn" disabled={scenes.length>=48 || length>179.75} onClick={() => arrange('insert')}>
                        <Plus size={15}/>{t('Add scene', 'הוספת סצנה')}
                      </button>
                      <button className="icon" disabled={scenes.length===1} aria-label={t('Remove scene', 'הסרת סצנה')}
                        onClick={() => arrange('remove')}><Trash2 size={15}/></button>
                    </div>
                    <div className="form-grid">
                      <Field title={t('Scene title', 'שם הסצנה')}>
                        <input
                          dir="auto"
                          value={scene.title || ''}
                          onChange={(e) => sceneEdit({ title: e.target.value })}
                        />
                      </Field>
                      <Field title={t('Duration (seconds)', 'משך בשניות')}>
                        <input
                          type="number"
                          min=".2"
                          max="90"
                          step=".1"
                          value={scene.duration}
                          onChange={(e) => {
                            const value = Number(e.target.value);
                            const next = scenes.map((s, i) =>
                              i === selected ? { ...s, duration: value } : s,
                            );
                            edit({
                              ...draft,
                              scenes: next,
                              duration: next.reduce((a, s) => a + Number(s.duration), 0),
                            });
                          }}
                        />
                      </Field>
                    </div>
                    <Field title={t('Narration & captions', 'קריינות וכתוביות')}>
                      <textarea
                        rows={3}
                        dir="auto"
                        value={scene.narration || ''}
                        onChange={(e) => sceneEdit({ narration: e.target.value, words: null })}
                      />
                    </Field>
                    <div className="form-grid">
                      <Field title={t('Motion graphic', 'גרפיקה בתנועה')}>
                        <select
                          value={scene.asset_path || scene.asset_id ? '' : scene.visual || ''}
                          onChange={(e) => sceneEdit({ visual:e.target.value, asset_id:null, asset_path:null })}
                        >
                          {(scene.asset_path || scene.asset_id) && <option value="" disabled>{t('Using footage or image', 'שימוש בווידאו או תמונה')}</option>}
                          {[
                            'globe',
                            'equator',
                            'wind',
                            'ocean',
                            'orbit',
                            'ripple',
                            'prism',
                            'fold',
                            'spectrum',
                            'constellation',
                          ].map((m) => (
                            <option key={m}>{m}</option>
                          ))}
                        </select>
                      </Field>
                      <button
                        type="button"
                        className="btn scene-regen"
                        onClick={() =>
                          action('revision', { instruction: 'Regenerate scene ' + (selected + 1) }, true)
                        }
                      >
                        <RefreshCw size={15} />
                        {t('Regenerate scene', 'יצירת סצנה מחדש')}
                      </button>
                    </div>
                    {data.assets.some((a) => ['image', 'video', 'footage', 'product'].includes(a.kind)) && (
                      <Field title={t('Scene asset', 'מדיה לסצנה')}>
                        <select
                          value={scene.asset_id || ''}
                          onChange={(e) =>
                            sceneEdit({ asset_id: e.target.value || null, asset_path: null })
                          }
                        >
                          <option value="">{t('Generated visual', 'מדיה שנוצרה')}</option>
                          {data.assets
                            .filter((a) => ['image', 'video', 'footage', 'product'].includes(a.kind))
                            .map((a) => (
                              <option key={a.id} value={a.id}>
                                {a.name}
                              </option>
                            ))}
                        </select>
                      </Field>
                    )}
                  </>
                ) : tab === 'layers' ? (
                  <SceneLayers scene={scene} edit={sceneEdit} first={selected === 0} />
                ) : tab === 'mix' ? (
                  <>
                    <Field title={t('Music volume', 'עוצמת המוזיקה')}>
                      <input
                        type="range"
                        min="0"
                        max="1"
                        step=".01"
                        value={draft.music_volume ?? 0.16}
                        onChange={(e) => edit({ ...draft, music_volume: Number(e.target.value) })}
                      />
                    </Field>
                    <Field title={t('Effects volume', 'עוצמת אפקטים')}>
                      <input type="range" min="0" max="1" step=".01" value={draft.sfx_volume ?? .52}
                        onChange={(e) => edit({ ...draft, sfx_volume: Number(e.target.value) })} />
                    </Field>
                    {data.assets.some((a) => ['music', 'sfx', 'audio'].includes(a.kind)) && (
                      <div className="form-grid">
                        <Field title={t('Music track', 'רצועת מוזיקה')}>
                          <select value={draft.music_id || ''} onChange={(e) => edit({ ...draft, music_id:e.target.value || null })}>
                            <option value="">{t('Original score', 'מוזיקה מקורית')}</option>
                            {data.assets.filter((a) => ['music','audio'].includes(a.kind)).map((a) =>
                              <option value={a.id} key={a.id}>{a.name}</option>)}
                          </select>
                        </Field>
                        <Field title={t('Scene effect', 'אפקט לסצנה')}>
                          <select value={scene.sfx_id || ''} onChange={(e) => sceneEdit({ sfx_id:e.target.value || null })}>
                            <option value="">{t('Automatic', 'אוטומטי')}</option>
                            {data.assets.filter((a) => ['sfx','audio'].includes(a.kind)).map((a) =>
                              <option value={a.id} key={a.id}>{a.name}</option>)}
                          </select>
                        </Field>
                      </div>
                    )}
                    {data.assets.some((a) => ['voiceover', 'audio'].includes(a.kind)) && (
                      <Field title={t('Scene recording', 'הקלטה לסצנה')}>
                        <select
                          value={scene.voice_id || ''}
                          onChange={(e) => sceneEdit({ voice_id: e.target.value || null, words: null })}
                        >
                          <option value="">{scene.rendered_voice && scene.voice_id !== null
                            ? t('Archived take', 'הקלטה שמורה') : t('Synthesize narration', 'יצירת קריינות')}</option>
                          {data.assets
                            .filter((a) => ['voiceover', 'audio'].includes(a.kind))
                            .map((a) => (
                              <option value={a.id} key={a.id}>
                                {a.name}
                              </option>
                            ))}
                        </select>
                      </Field>
                    )}
                    {scene.voice_id && <Recording key={scene.id + scene.voice_id} scene={scene} language={draft.language} apply={sceneEdit} />}
                    <div className="form-grid">
                      <Field title={t('Subtitle color', 'צבע הכתוביות')}>
                        <input
                          type="color"
                          value={draft.subtitle_color || '#FFFFFF'}
                          onChange={(e) => edit({ ...draft, subtitle_color: e.target.value })}
                        />
                      </Field>
                      <Field title={t('Voice name', 'שם הקול')}>
                        <input
                          dir="auto"
                          value={draft.voice || 'auto'}
                          onChange={(e) => edit({ ...draft, voice: e.target.value })}
                        />
                      </Field>
                    </div>
                    <div className="form-grid">
                      <Field title={t('Caption style', 'סגנון כתוביות')}>
                        <select value={draft.subtitle_style || 'cinematic'}
                          onChange={(e) => edit({ ...draft, subtitle_style:e.target.value })}>
                          <option value="cinematic">{t('Cinematic', 'קולנועי')}</option>
                          <option value="minimal">{t('Minimal', 'מינימלי')}</option>
                          <option value="bold">{t('Bold pop', 'הדגשה קופצת')}</option>
                        </select>
                      </Field>
                      <Field title={t('Words per line', 'מילים בשורה')}>
                        <input type="number" min={1} max={9} value={draft.subtitle_group ?? (draft.subtitle_style==='bold' ? 3 : 5)}
                          onChange={(e) => edit({ ...draft, subtitle_group: Number(e.target.value) })} />
                      </Field>
                      <Field title={t('Caption size', 'גודל כתוביות')}>
                        <input type="range" min=".65" max="1.5" step=".05" value={draft.subtitle_scale ?? 1}
                          onChange={(e) => edit({ ...draft, subtitle_scale:Number(e.target.value) })} />
                      </Field>
                      <Field title={t('Vertical position', 'מיקום אנכי')}>
                        <input type="range" min=".42" max=".84" step=".005" value={draft.subtitle_position ?? .775}
                          onChange={(e) => edit({ ...draft, subtitle_position:Number(e.target.value) })} />
                      </Field>
                    </div>
                    <Field title={t('Emphasize words', 'מילים להדגשה')}>
                      <input dir="auto" value={draft.subtitle_keywords || ''} maxLength={220}
                        onChange={(e) => edit({ ...draft, subtitle_keywords:e.target.value })} />
                    </Field>
                    <label className="checkbox">
                      <input type="checkbox" checked={!!draft.subtitle_box}
                        onChange={(e) => edit({ ...draft, subtitle_box:e.target.checked })} />
                      {t('Dark caption background', 'רקע כהה לכתוביות')}
                    </label>
                    <label className="checkbox">
                      <input
                        type="checkbox"
                        checked={draft.subtitles !== false}
                        onChange={(e) => edit({ ...draft, subtitles: e.target.checked })}
                      />
                      {t('Show subtitles', 'הצגת כתוביות')}
                    </label>
                  </>
                ) : (
                  <>
                    <Field title={t('Revision request', 'הנחיות לשינוי')}>
                      <textarea
                        dir="auto"
                        placeholder={t('Make the music quieter…', 'הנמך את עוצמת המוזיקה…')}
                        rows={3}
                        value={instruction}
                        onChange={(e) => setInstruction(e.target.value)}
                      />
                    </Field>
                    <button
                      className="btn"
                      disabled={!instruction.trim()}
                      onClick={() => action('revision', { instruction }, true)}
                    >
                      <Sparkles size={15} />
                      {t('Apply revision', 'ביצוע שינוי')}
                    </button>
                  </>
                )}
              </fieldset>
              <div className="edit-actions">
                <button
                  className="btn"
                  disabled={!dirty || running || busy}
                  onClick={() =>
                    run(async () => {
                      await persist();
                      await get();
                      notify(t('Version saved.', 'הגרסה נשמרה.'));
                    })
                  }
                >
                  <Save size={15} />
                  {t('Save version', 'שמירת גרסה')}
                </button>
                <button
                  className="btn primary"
                  disabled={running || busy}
                  onClick={() => action('render', {}, true)}
                >
                  <Film size={15} />
                  {t('Render cut', 'רינדור הסרטון')}
                </button>
              </div>
            </section>
          ) : (
            !running && (
              <section className="panel pad">
                <button className="btn" disabled={busy} onClick={() => action('render')}>
                  <RefreshCw size={15} />
                  {draft?.dry_run
                    ? t('Generate with configured budget', 'הפקה בכפוף לתקציב')
                    : t('Resume production', 'המשך הפקה')}
                </button>
              </section>
            )
          )}
          <section className="panel logs">
            <details open={running}>
              <summary>
                {t('Production log', 'יומן הפקה')} <span>{p.logs?.length || 0}</span>
              </summary>
              <ul>
                {(p.logs || []).map((l: Dict, i: number) => (
                  <li key={i}>
                    <time>
                      {l.created_at
                        ? new Date(l.created_at).toLocaleTimeString([], {
                            hour: '2-digit',
                            minute: '2-digit',
                          })
                        : ''}
                    </time>
                    <span>
                      <b>{l.stage}</b> {l.message !== l.stage && l.message}
                    </span>
                  </li>
                ))}
              </ul>
            </details>
          </section>
          {(p.quality || p.preview_quality) && <ReviewPanel quality={p.quality || p.preview_quality} review={p.review} />}
          {(p.cost || draft?.cost) && <Costs cost={p.cost || draft?.cost} />}
          {p.files && Object.keys(p.files).length > 0 && (
            <section className="panel logs">
              <details>
                <summary>{t('Export files and reports', 'קבצי ייצוא ודוחות')}</summary>
                <div className="file-links">
                  {Object.entries(p.files).map(
                    ([name, url]) =>
                      safeMedia(url) && (
                        <a key={name} href={safeMedia(url)} download>
                          <Download size={14} />
                          {name}
                        </a>
                      ),
                  )}
                </div>
              </details>
            </section>
          )}
          {draft?.social && (
            <section className="panel logs">
              <details>
                <summary>{t('Publishing copy', 'תוכן לפרסום')}</summary>
                <pre dir="auto">
                  {Object.values(draft.social)
                    .map((v) => (Array.isArray(v) ? v.join(' ') : typeof v === 'string' ? v : ''))
                    .filter(Boolean)
                    .join('\n\n')}
                </pre>
              </details>
            </section>
          )}
        </div>
      </div>
      {dialog && (
        <Modal
          title={
            dialog === 'delete'
              ? t('Delete this project?', 'למחוק את הפרויקט?')
              : t('Manage project', 'ניהול פרויקט')
          }
          close={() => {
            setTitle(p.title);
            setDialog('');
          }}
        >
          <fieldset className="tab-content" disabled={busy || running}>
            {dialog === 'delete' ? (
              <>
                <p>
                  {t(
                    'This removes the project and its saved versions.',
                    'פעולה זו מוחקת את הפרויקט ואת הגרסאות השמורות שלו.',
                  )}
                </p>
                <button
                  className="btn danger"
                  onClick={() =>
                    run(async () => {
                      await api(endpoint, 'DELETE');
                      await refresh();
                      go('projects');
                    })
                  }
                >
                  {t('Delete project', 'מחיקת פרויקט')}
                </button>
              </>
            ) : (
              <>
                <Field title={t('Project name', 'שם הפרויקט')}>
                  <input value={title} dir="auto" onChange={(e) => setTitle(e.target.value)} />
                </Field>
                <div className="actions">
                  <button
                    className="btn"
                    disabled={!title.trim()}
                    onClick={() =>
                      run(async () => {
                        await api(endpoint, 'PATCH', {
                          title,
                          base_version: p.version,
                          ...(dirty ? { timeline: draft } : {}),
                        });
                        await get();
                        await refresh();
                        setDialog('');
                      })
                    }
                  >
                    <Save size={15} />
                    {t('Rename', 'שינוי שם')}
                  </button>
                  <button className="btn" onClick={() => action('duplicate', {}, true)}>
                    <Copy size={15} />
                    {t('Duplicate', 'שכפול')}
                  </button>
                </div>
                <h3>{t('Version history', 'היסטוריית גרסאות')}</h3>
                <div className="versions">
                  {(p.versions || [])
                    .slice()
                    .reverse()
                    .map((v: Dict) => (
                      <div key={v.version}>
                        <span>
                          v{v.version} <small>{new Date(v.created_at).toLocaleString()}</small>
                        </span>
                        <button
                          className="text-btn"
                          disabled={v.version === p.version}
                          onClick={() => action('restore', { version: v.version }, true)}
                        >
                          <History size={14} />
                          {t('Restore', 'שחזור')}
                        </button>
                      </div>
                    ))}
                </div>
                <button className="text-btn destructive" onClick={() => setDialog('delete')}>
                  <Trash2 size={15} />
                  {t('Delete project', 'מחיקת פרויקט')}
                </button>
              </>
            )}
          </fieldset>
        </Modal>
      )}
    </>
  );
}

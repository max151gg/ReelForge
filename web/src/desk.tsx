import { useState, useEffect, useRef } from 'react';
import {
  Clapperboard,
  Sparkles,
  SlidersHorizontal,
  ArrowUpRight,
  Play,
  Film,
  ArrowRight,
  Clock3,
  RectangleVertical,
  Check,
  FolderOpen,
  ChevronRight,
  Dices,
  Monitor,
} from 'lucide-react';
import {
  api,
  useStudio,
  useText,
  PageHead,
  Field,
  Modal,
  active,
  presets,
  samplePrompt,
  getStored,
  store,
  Dict,
} from './studio';
import { ProjectRows } from './projects';
const demoVideo = '/examples/earth/video.mp4';
function PresetArt({ type }: { type: string }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const ctx = canvas.current?.getContext('2d');
    if (!ctx) return;
    const w = 240,
      h = 200;
    if (type === 'cinema') {
      const sky = ctx.createLinearGradient(0, 0, 0, h);
      sky.addColorStop(0, '#623037');
      sky.addColorStop(0.52, '#fe9956');
      sky.addColorStop(1, '#281c2c');
      ctx.fillStyle = sky;
      ctx.fillRect(0, 0, w, h);
      ctx.fillStyle = '#ffe6a4';
      ctx.beginPath();
      ctx.arc(143, 94, 42, 0, Math.PI * 2);
      ctx.fill();
      for (let layer = 0; layer < 6; layer++) {
        ctx.fillStyle = ['#b86346', '#954039', '#692f34', '#462632', '#30202d', '#191b24'][layer];
        ctx.beginPath();
        ctx.moveTo(0, h);
        for (let x = 0; x <= w; x++) {
          const ridge =
            16 * Math.sin(x * 0.026 + layer * 3) +
            7 * Math.sin(x * 0.042 + layer) +
            3 * Math.sin(x * 0.27 + layer) +
            Math.sin(x * 2.15);
          ctx.lineTo(x, 92 + layer * 15 + ridge);
        }
        ctx.lineTo(w, h);
        ctx.fill();
      }
    } else if (type === 'science') {
      const glow = ctx.createRadialGradient(114, 150, 0, 114, 150, 178);
      glow.addColorStop(0, '#89e6ff');
      glow.addColorStop(0.68, '#15385b');
      glow.addColorStop(1, '#040d1a');
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, w, h);
      for (let i = 0; i < 98; i++) {
        ctx.fillStyle = 'rgba(210,242,255,' + (0.35 + Math.cos(i) * 0.3) + ')';
        ctx.fillRect((i * 41) % w, (i * i * 31) % h, 2, 2);
      }
      ctx.save();
      ctx.translate(117, 98);
      ctx.rotate(-0.47);
      const planet = ctx.createRadialGradient(-36, -40, 8, 5, 4, 76);
      planet.addColorStop(0, '#8cd9fd');
      planet.addColorStop(0.54, '#326499');
      planet.addColorStop(0.95, '#091933');
      ctx.fillStyle = planet;
      ctx.beginPath();
      ctx.arc(0, 0, 67, 0, Math.PI * 2);
      ctx.fill();
      for (let i = 0; i < 13; i++) {
        ctx.beginPath();
        ctx.strokeStyle = 'rgba(174,216,255,' + (0.55 + (i % 3) * 0.13) + ')';
        ctx.lineWidth = (i % 3) + 1;
        ctx.ellipse(0, 0, 119 + i * 2, 20 + i * 1.3, 0, -0.92, Math.PI + 1);
        ctx.stroke();
      }
      ctx.restore();
    } else {
      ctx.fillStyle = '#1b3430';
      ctx.fillRect(0, 0, w, h);
      ctx.lineWidth = 2;
      for (let i = 0; i < 38; i++) {
        ctx.strokeStyle = i % 5 === 0 ? '#f2f8af' : '#9cd7a9';
        ctx.beginPath();
        ctx.ellipse(119, 94, 42 + i * 2.1, 17 + i * 0.73, i * 0.044 - 0.65, 0, Math.PI * 2);
        ctx.stroke();
      }
    }
  }, [type]);
  return <canvas aria-hidden="true" width={240} height={200} ref={canvas} />;
}
export function Desk() {
  const { data, go, run, busy, ready, he, notify } = useStudio(),
    t = useText();
  const [brief, setBrief] = useState(() => getStored('brief', ''));
  const [opts, setOpts] = useState<Dict>(() => ({
    mode: data.settings.default_mode || 'demo',
    duration: data.settings.default_duration || 30,
    style: data.settings.default_style || 'Dark Cinematic',
    language: 'auto',
    aspect_ratio: '9:16',
    resolution: 1080,
    fps: 30,
    subtitles: true,
    music_volume: 0.16,
    subtitle_color: '#F3EDC5',
    visual_provider: 'auto',
    voice_provider: 'local',
    research: 'auto',
    asset_ids: [],
    budget_usd: data.settings.budget_usd || 0,
  }));
  const [advanced, setAdvanced] = useState(false),
    [picker, setPicker] = useState(false),
    [movie, setMovie] = useState(false),
    [film, setFilm] = useState('earth'),
    [available, setAvailable] = useState(false);
  const once = useRef(false),
    area = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    if (ready && !once.current) {
      once.current = true;
      setOpts((o) => ({
        ...o,
        mode: data.settings.default_mode || 'demo',
        duration: data.settings.default_duration || 30,
        style: data.settings.default_style || 'Dark Cinematic',
        budget_usd: data.settings.budget_usd || 0,
        style_id: data.styles.find((s) => s.id === getStored('style_id', ''))?.id || '',
      }));
    }
  }, [ready, data.settings]);
  useEffect(() => {
    let live = true;
    fetch(demoVideo, { headers: { Range: 'bytes=0-0' } })
      .then((r) => {
        if (live)
          setAvailable(
            r.ok && (!r.headers.get('Content-Type') || !r.headers.get('Content-Type')!.includes('html')),
          );
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, []);
  const pref = (key: string, val: unknown) => setOpts((o) => ({ ...o, [key]: val }));
  const [limits, setLimits] = useState<Dict | null>(null);
  const [explicitColor, setExplicitColor] = useState(false);
  const [explicitDuration, setExplicitDuration] = useState(false);
  useEffect(() => {
    let live = true;
    api('costs')
      .then((c) => {
        if (live) setLimits(c.remaining_server_usd);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [data.stats.exports]);
  const updateBrief = (s: string) => {
    setBrief(s);
    store('brief', s);
  };
  const sample = (s: string) => {
    updateBrief(s);
    setPicker(false);
    area.current?.focus();
  };
  const generate = async () => {
    if (!brief.trim()) {
      area.current?.focus();
      return;
    }
    await run(async () => {
      const p = await api('projects', 'POST', {
        prompt: brief.trim(),
        options: {
          ...opts,
          subtitle_color: explicitColor ? opts.subtitle_color : undefined,
          duration: explicitDuration
            ? opts.duration
            : Number(brief.match(/\b(\d{1,3})[ -]*(?:seconds?|secs?|שניות)/i)?.[1] || opts.duration),
          language: opts.brand_id && opts.language === 'auto' ? undefined : opts.language,
          subtitle_style: opts.subtitle_style || undefined,
          dry_run: opts.mode !== 'demo' && !!opts.dry_run,
          provider: opts.mode === 'demo' ? 'local' : 'openai',
        },
      });
      await apiUpdate();
      store('brief', '');
      go('projects/' + p.id);
    });
  };
  const { refresh: apiUpdate } = useStudio();
  const current = data.projects.filter(active),
    done = data.projects.filter((p) => p.status === 'completed' || p.status === 'ready');
  const examples = [
    ['Earth at a standstill', 'כדור הארץ עוצר', samplePrompt],
    ['First light', 'האור הראשון', 'Create an original motion poem about first light.'],
    [
      'Read my script',
      'הקראת תסריט',
      'Script: The city wakes slowly. A window catches the first light. One small moment changes the whole morning.',
    ],
  ];
  const quick = [
    {
      name: 'Dark Cinematic',
      he: 'קולנועי אפל',
      tone: t('Atmospheric · Measured', 'אטמוספרי · מדוד'),
      art: 'cinema',
    },
    {
      name: 'Science and Space',
      he: 'מדע וחלל',
      tone: t('Expansive · Precise', 'רחב יריעה · מדויק'),
      art: 'science',
    },
    {
      name: 'Minimalist Motion Graphics',
      he: 'גרפיקה בתנועה',
      tone: t('Graphic · Rhythmic', 'גרפי · קצבי'),
      art: 'motion',
    },
  ];
  return (
    <>
      <PageHead
        title={t('Production studio', 'אולפן ההפקה')}
        sub={t('Shape your idea into a finished reel.', 'הופכים רעיון לסרטון ערוך.')}
      >
        <a className="btn ghost view-projects" href="#/projects">
          <FolderOpen size={16} />
          {t('My projects', 'הפרויקטים שלי')}
        </a>
      </PageHead>
      <div className="hero-grid">
        <section className="composer panel">
          <header className="compose-title">
            <span className="accent-icon">
              <Clapperboard size={20} />
            </span>
            <h2>{t('Director’s brief', 'הנחיות בימוי')}</h2>
            <span className="spacer" />
            <span className="tiny status-dot">
              {opts.mode === 'demo' ? t('LOCAL DEMO', 'הדגמה מקומית') : t('CLOUD MODE', 'מצב ענן')}
            </span>
          </header>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void generate();
            }}
          >
            <label className="brief-label" htmlFor="brief">
              {t('What are we making?', 'מה ניצור היום?')}
            </label>
            <div className="prompt-box">
              <textarea
                id="brief"
                ref={area}
                value={brief}
                onChange={(e) => updateBrief(e.target.value)}
                maxLength={8000}
                required
                dir="auto"
                placeholder={t(
                  'A cinematic science reel about what would happen if Earth suddenly stopped rotating…',
                  'סרטון מדע קולנועי על מה שיקרה אם כדור הארץ יפסיק להסתובב…',
                )}
              />
              <div className="prompt-bottom">
                <button className="mini-btn" type="button" onClick={() => setPicker(true)}>
                  <Dices size={14} />
                  {t('Try a brief', 'רעיון לדוגמה')}
                </button>
                <small>{brief.length.toLocaleString()} / 8k</small>
              </div>
            </div>
            {opts.mode === 'demo' && (
              <p className="hint scope">
                {t(
                  'Demo stories cover Earth stopping and First Light. Start with “Script:” for your own narration.',
                  'ההדגמה כוללת את עצירת כדור הארץ ואת אור ראשון. לקריינות משלכם, התחילו במילה ״תסריט:״.',
                )}
              </p>
            )}
            <div className="spec-line">
              <span>
                <RectangleVertical size={13} />
                <bdi>{opts.aspect_ratio}</bdi>
              </span>
              <i />
              <span>
                <Clock3 size={13} />
                {opts.duration}
                {t('s', ' שנ׳')}
              </span>
              <i />
              <span>
                <Monitor size={14} />
                {opts.resolution}p
              </span>
              <div className="spacer" />
              <button
                type="button"
                className={'text-btn ' + (advanced ? 'selected' : '')}
                onClick={() => setAdvanced(!advanced)}
                aria-expanded={advanced}
              >
                <SlidersHorizontal size={14} />
                {t('Advanced', 'התאמה אישית')}
              </button>
            </div>
            {advanced && (
              <div className="advanced">
                <Options
                  opts={opts}
                  change={(k, v) => {
                    if (k === 'subtitle_color') setExplicitColor(true);
                    if (k === 'duration') setExplicitDuration(true);
                    pref(k, v);
                  }}
                />
              </div>
            )}
            {opts.mode !== 'demo' &&
              !opts.dry_run &&
              !data.providers.find((p) => p.id === 'openai')?.configured && (
                <p className="error">
                  {t(
                    'OpenAI setup is required for a new cloud script. You can still run a cost estimate.',
                    'תסריט חדש בענן דורש הגדרת OpenAI. עדיין ניתן לחשב הערכת עלות.',
                  )}
                </p>
              )}
            <div className="compose-footer">
              <small>
                <i className="dot" />
                {opts.mode === 'demo'
                  ? t('Runs locally · $0 API cost', 'הפקה מקומית · ללא עלות API')
                  : t('Provider budget applies', 'בכפוף לתקציב הספק')}
              </small>
              <button
                type="submit"
                className="btn primary"
                disabled={
                  busy ||
                  !ready ||
                  (opts.mode !== 'demo' &&
                    !opts.dry_run &&
                    !data.providers.find((p) => p.id === 'openai')?.configured)
                }
              >
                <Sparkles size={16} />
                {busy
                  ? t('Working…', 'בתהליך…')
                  : opts.mode !== 'demo' && opts.dry_run
                    ? t('Estimate cost', 'הערכת עלות')
                    : t('Generate video', 'יצירת סרטון')}
                <ArrowRight size={15} />
              </button>
            </div>
          </form>
        </section>
        <article className="screening">
          <div className="cover-art" />
          <div className="poster-mask" />
          <div className="screening-top">
            <span className="film-label">
              <span className="edge-dot" />
              {t('Screening room', 'חדר הקרנה')}
            </span>
            <span className="film-icon">
              <Film size={17} />
            </span>
          </div>
          <div className="poster-caption">
            <span className="poster-small">{t('LOCAL DEMONSTRATION', 'הדגמה מקומית')}</span>
            <h2>
              {he ? (
                <>
                  כשהעולם
                  <br />
                  עצר.
                </>
              ) : (
                <>
                  When Earth
                  <br />
                  stood still.
                </>
              )}
            </h2>
            <div className="poster-line" />
            <div className="poster-bottom">
              <p>
                {t('Cinematic science', 'מדע קולנועי')}
                <span>・</span>
                <bdi>9:16</bdi>
              </p>
              {available ? (
                <button
                  className="play"
                  onClick={() => setMovie(true)}
                  aria-label={t('Play demonstration', 'ניגון הדגמה')}
                >
                  <Play size={17} fill="currentColor" />
                </button>
              ) : (
                <button
                  className="play"
                  onClick={() => sample(samplePrompt)}
                  aria-label={t('Use demonstration brief', 'שימוש בהנחיות ההדגמה')}
                >
                  <ArrowUpRight size={19} />
                </button>
              )}
            </div>
          </div>
        </article>
      </div>
      <div className="section-head shelf-head">
        <div>
          <span className="eyebrow">{t('Creative direction', 'כיוון יצירתי')}</span>
          <h2>{t('Preset shelf', 'מדף הסגנונות')}</h2>
        </div>
        <button
          className="text-btn"
          onClick={() => {
            setAdvanced(true);
            window.setTimeout(() => document.getElementById('preset-select')?.focus(), 0);
          }}
        >
          {t('All presets', 'כל הסגנונות')}
          <ArrowRight size={14} />
        </button>
      </div>
      <div className="preset-grid">
        {quick.map((q) => (
          <button
            key={q.art}
            className={'preset ' + (opts.style === q.name ? 'chosen' : '')}
            onClick={() => pref('style', q.name)}
            aria-pressed={opts.style === q.name}
          >
            <div className={'preset-art ' + q.art}>
              <PresetArt type={q.art} />
              {opts.style === q.name && (
                <span className="check">
                  <Check size={12} strokeWidth={3} />
                </span>
              )}
            </div>
            <div className="preset-info">
              <strong>{he ? q.he : q.name}</strong>
              <span>{q.tone}</span>
            </div>
            <ChevronRight className="preset-arrow" size={17} />
          </button>
        ))}
      </div>
      <div className="bottom-grid">
        <section>
          <div className="section-head">
            <h2>{t('Recent projects', 'פרויקטים אחרונים')}</h2>
            <a className="text-btn" href="#/projects">
              {t('View library', 'לספרייה')}
              <ArrowRight size={14} />
            </a>
          </div>
          <ProjectRows items={data.projects.slice(0, 4)} />
        </section>
        <section>
          <div className="section-head">
            <h2>{t('Studio activity', 'פעילות באולפן')}</h2>
            <a className="text-btn" href="#/settings">
              {t('Providers', 'ספקים')}
              <ArrowRight size={14} />
            </a>
          </div>
          <div className="activity">
            <div>
              <span>{t('Active productions', 'הפקות פעילות')}</span>
              <strong>{current.length}</strong>
            </div>
            <div>
              <span>{t('Completed projects', 'פרויקטים שהושלמו')}</span>
              <strong>{done.length}</strong>
            </div>
            <div>
              <span>{t('Project budget cap', 'תקרת תקציב לפרויקט')}</span>
              <strong>${Number(data.settings.budget_usd || 0).toFixed(2)}</strong>
            </div>
            {limits && (
              <div>
                <span>{t('Remaining today / month', 'יתרה להיום / לחודש')}</span>
                <strong dir="ltr">
                  ${Number(limits.day).toFixed(2)} / ${Number(limits.month).toFixed(2)}
                </strong>
              </div>
            )}
          </div>
        </section>
      </div>
      {picker && (
        <Modal title={t('Choose a starting brief', 'בחירת רעיון להתחלה')} close={() => setPicker(false)}>
          <div className="list">
            {examples.map(([en, iw, s]) => (
              <button
                key={en}
                className="list-button"
                onClick={() =>
                  sample(
                    he && s === samplePrompt
                      ? 'צרו סרטון קולנועי בן 30 שניות על מה שיקרה אם כדור הארץ יפסיק להסתובב.'
                      : s,
                  )
                }
              >
                <div>
                  <strong>{he ? iw : en}</strong>
                  <small dir="auto">{s}</small>
                </div>
                <ArrowUpRight size={16} />
              </button>
            ))}
          </div>
        </Modal>
      )}
      {movie && (
        <Modal title={film === 'earth' ? t('When Earth stood still', 'כשהעולם עצר') : t('Light in motion', 'אור בתנועה')} close={() => setMovie(false)}>
          <div className="modal-actions">
            <button className="text-btn" disabled={film==='earth'} onClick={() => setFilm('earth')}>English · 31s</button>
            <button className="text-btn" disabled={film==='hebrew'} onClick={() => setFilm('hebrew')}>עברית · 10s</button>
          </div>
          <video
            className="demo-player"
            src={'/examples/' + film + '/video.mp4'}
            controls
            autoPlay
            playsInline
            onError={() => notify(t('The demonstration could not be opened.', 'פתיחת ההדגמה נכשלה.'))}
          />
          <div className="modal-actions">
            <button
              className="btn"
              onClick={() => {
                  sample(film === 'earth' ? samplePrompt : 'תסריט: קו של אור נע על פני המסך. עשרים וארבע שעות, ורגע אחד של שקט.');
                setMovie(false);
              }}
            >
              {t('Use this brief', 'שימוש בהנחיות אלו')}
            </button>
            <button className="btn" disabled={busy} onClick={() => run(async () => {
              const archive = await fetch('/examples/' + film + '/project.zip');
              if (!archive.ok) throw new Error(t('Render the demo archive first.', 'יש להפיק את ארכיון ההדגמה.'));
              const project = await api('import', 'POST', await archive.blob());
              await apiUpdate();
              setMovie(false);
              go('projects/' + project.id);
            })}>{t('Edit a copy', 'עריכת עותק')}</button>
            <a className="btn primary" href={'/examples/' + film + '/video.mp4'} download>
              {t('Download MP4', 'הורדת MP4')}
            </a>
          </div>
        </Modal>
      )}
    </>
  );
}
function Options({ opts, change }: { opts: Dict; change: (key: string, v: any) => void }) {
  const { data } = useStudio(),
    t = useText();
  const select = (
    key: string,
    label: string,
    choices: [string | number, string][],
    numeric = false,
    id?: string,
  ) => (
    <Field title={label}>
      <select
        id={id}
        value={opts[key] ?? ''}
        onChange={(e) => change(key, numeric ? Number(e.target.value) : e.target.value)}
      >
        {choices.map(([v, l]) => (
          <option key={v} value={v}>
            {l}
          </option>
        ))}
      </select>
    </Field>
  );
  return (
    <div className="form-grid">
      {select(
        'style',
        t('Creative preset', 'סגנון עריכה'),
        presets.map((x) => [x, x]),
        false,
        'preset-select',
      )}
      {select('mode', t('Production mode', 'מצב הפקה'), [
        ['demo', t('Local demo', 'הדגמה מקומית')],
        ['economy', 'Economy'],
        ['balanced', 'Balanced'],
        ['cinematic', 'Cinematic'],
        ['custom', 'Custom'],
      ])}
      <Field title={t('Duration (seconds)', 'משך בשניות')}>
        <input
          type="number"
          min="5"
          max="180"
          value={opts.duration}
          onChange={(e) => change('duration', Number(e.target.value))}
        />
      </Field>
      {select('language', t('Narration language', 'שפת הקריינות'), [
        ['auto', t('Automatic', 'אוטומטי')],
        ['en', 'English'],
        ['he', 'עברית'],
      ])}
      {select('platform', t('Platform', 'פלטפורמה'), [
        ['instagram', 'Instagram Reels'],
        ['youtube', 'YouTube Shorts'],
        ['tiktok', 'TikTok'],
      ])}
      {select('aspect_ratio', t('Aspect ratio', 'יחס ממדים'), [
        ['9:16', '9:16'],
        ['1:1', '1:1'],
        ['16:9', '16:9'],
      ])}
      {select(
        'resolution',
        t('Resolution', 'רזולוציה'),
        [
          [720, '720p'],
          [1080, '1080p'],
        ],
        true,
      )}
      {select(
        'fps',
        t('Frame rate', 'קצב תמונות'),
        [24, 30, 60].map((n) => [n, n + ' FPS']),
        true,
      )}
      <Field title={t('Music level', 'עוצמת מוזיקה')}>
        <input
          type="range"
          min="0"
          max="1"
          step=".01"
          value={opts.music_volume}
          onChange={(e) => change('music_volume', Number(e.target.value))}
        />
      </Field>
      <Field title={t('Subtitle color', 'צבע כתוביות')}>
        <input
          type="color"
          value={opts.subtitle_color}
          onChange={(e) => change('subtitle_color', e.target.value)}
        />
      </Field>
      <label className="checkbox">
        <input
          type="checkbox"
          checked={opts.subtitles}
          onChange={(e) => change('subtitles', e.target.checked)}
        />
        {t('Burn in subtitles', 'שילוב כתוביות בסרטון')}
      </label>
      {select('subtitle_style', t('Subtitle style', 'סגנון כתוביות'), [
        ['', t('From preset', 'לפי הסגנון')],
        ['cinematic', t('Cinematic', 'קולנועי')],
        ['minimal', t('Minimal', 'מינימלי')],
        ['bold', t('Bold', 'מודגש')],
      ])}
      {opts.mode !== 'demo' && (
        <>
          {select('visual_provider', t('Visual source', 'מקור המדיה'), [
            ['auto', t('Automatic', 'אוטומטי')],
            ['motion', 'Motion graphics'],
            ['pexels', 'Pexels'],
            ['openai', 'OpenAI Images'],
            ['runway', 'Runway'],
          ])}
          {select('voice_provider', t('Voice provider', 'ספק קריינות'), [
            ['local', t('Local voice', 'קול מקומי')],
            ['openai', 'OpenAI'],
          ])}
          {select('research', t('Research', 'מחקר'), [
            ['auto', t('Automatic', 'אוטומטי')],
            ['off', t('Off', 'כבוי')],
            ['required', t('Required', 'נדרש')],
          ])}
          <Field title={t('Project budget (USD)', 'תקציב בדולרים')}>
            <input
              type="number"
              min="0"
              step=".01"
              value={opts.budget_usd}
              onChange={(e) => change('budget_usd', Number(e.target.value))}
            />
          </Field>
        </>
      )}
      {opts.mode !== 'demo' && (
        <label className="checkbox">
          <input
            type="checkbox"
            checked={!!opts.dry_run}
            onChange={(e) => change('dry_run', e.target.checked)}
          />
          {t('Estimate only · no provider calls', 'הערכת עלות בלבד · ללא פניות לספקים')}
        </label>
      )}
      {data.brands.length > 0 &&
        select('brand_id', t('Brand kit', 'ערכת מותג'), [
          ['', '—'],
          ...data.brands.map((b) => [b.id, b.name] as [string, string]),
        ])}
      {data.styles.length > 0 &&
        select('style_id', t('Saved style', 'סגנון שמור'), [
          ['', '—'],
          ...data.styles.map((b) => [b.id, b.name] as [string, string]),
        ])}
      {data.assets.some((a) => ['image', 'video', 'footage', 'product', 'music', 'logo', 'sfx', 'voiceover'].includes(a.kind)) && (
        <Field title={t('Source assets (multi-select)', 'קובצי מקור (בחירה מרובה)')}>
          <select
            multiple
            value={opts.asset_ids}
            onChange={(e) =>
              change(
                'asset_ids',
                [...e.target.selectedOptions].map((o) => o.value),
              )
            }
          >
            {data.assets
              .filter((a) => ['image', 'video', 'footage', 'product', 'music', 'logo', 'sfx', 'voiceover'].includes(a.kind))
              .map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name}
                </option>
              ))}
          </select>
        </Field>
      )}
    </div>
  );
}

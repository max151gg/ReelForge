import { useEffect, useState } from 'react';
import {
  AudioLines,
  Check,
  Copy,
  Download,
  Image,
  Images,
  Pencil,
  Plus,
  Save,
  ScanEye,
  Search,
  Trash2,
  Upload,
  Waves,
  X,
} from 'lucide-react';
import {
  api,
  Dict,
  Field,
  getStored,
  Modal,
  PageHead,
  presets,
  safeMedia,
  store,
  useStudio,
  useText,
} from './studio';

const videoKinds = ['reference', 'video', 'footage'];
const imageKinds = ['image', 'product', 'logo'];
const assetsFilter = (kind: string) =>
  videoKinds.includes(kind) ? 'video' : imageKinds.includes(kind) ? 'image' : 'audio';

function UploadForm({ done, reference = false }: { done: (asset: Dict) => void; reference?: boolean }) {
  const { busy, run, refresh } = useStudio(),
    t = useText();
  const [file, setFile] = useState<File>(),
    [license, setLicense] = useState('');
  const [kind, setKind] = useState(reference ? 'reference' : '');
  const roles = [
    ['', t('Detect from file', 'זיהוי לפי קובץ')],
    ['footage', t('Footage', 'חומר גלם')],
    ['reference', t('Style reference', 'השראה לסגנון')],
    ['product', t('Product image', 'תמונת מוצר')],
    ['logo', t('Logo', 'לוגו')],
    ['music', t('Music', 'מוזיקה')],
    ['voiceover', t('Voiceover', 'קריינות')],
    ['sfx', t('Sound effect', 'אפקט קול')],
  ];
  return (
    <form
      className="stack"
      onSubmit={(e) => {
        e.preventDefault();
        if (!file) return;
        void run(async () => {
          const args = new URLSearchParams({ name: file.name, license: license.trim(), kind });
          const record = await api('assets?' + args, 'POST', file);
          await refresh();
          done(record);
        });
      }}
    >
      <Field title={t('Media file · up to 128 MB', 'קובץ מדיה · עד 128 מ״ב')}>
        <input
          type="file"
          required
          accept={
            reference ? '.mov,.mp4,.webm' : '.mov,.mp4,.webm,.jpg,.jpeg,.png,.webp,.wav,.mp3,.m4a,.ogg'
          }
          onChange={(e) => setFile(e.target.files?.[0])}
        />
      </Field>
      {!reference && (
        <Field title={t('Media role', 'סוג המדיה')}>
          <select value={kind} onChange={(e) => setKind(e.target.value)}>
            {roles.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </Field>
      )}
      <Field title={t('Source and license', 'מקור ורישיון')}>
        <textarea
          rows={3}
          maxLength={1600}
          dir="auto"
          required
          placeholder={t(
            'Creator, usage rights and source URL, if applicable',
            'יוצר, זכויות שימוש וקישור למקור, אם קיים',
          )}
          value={license}
          onChange={(e) => setLicense(e.target.value)}
        />
      </Field>
      <div className="actions">
        <button className="btn primary" disabled={busy || !file || !license.trim()}>
          <Upload size={16} />
          {busy ? t('Uploading…', 'מעלה…') : t('Add to library', 'הוספה לספרייה')}
        </button>
      </div>
    </form>
  );
}

export function Assets() {
  const { data } = useStudio(),
    t = useText();
  const [query, setQuery] = useState(''),
    [filter, setFilter] = useState(''),
    [adding, setAdding] = useState(false);
  const matches = data.assets.filter(
    (a) =>
      (!filter || assetsFilter(a.kind) === filter) && a.name.toLowerCase().includes(query.toLowerCase()),
  );
  return (
    <>
      <PageHead
        title={t('Asset library', 'ספריית מדיה')}
        sub={t('Keep source files and usage rights together.', 'קבצי מקור וזכויות שימוש במקום אחד.')}
      >
        <button className="btn primary" onClick={() => setAdding(true)}>
          <Upload size={16} />
          {t('Upload media', 'העלאת מדיה')}
        </button>
      </PageHead>
      <div className="filters">
        <label className="search">
          <Search size={16} />
          <input
            value={query}
            aria-label={t('Search assets', 'חיפוש מדיה')}
            placeholder={t('Search assets…', 'חיפוש מדיה…')}
            onChange={(e) => setQuery(e.target.value)}
          />
        </label>
        <select
          value={filter}
          aria-label={t('Media type', 'סוג מדיה')}
          onChange={(e) => setFilter(e.target.value)}
        >
          <option value="">{t('All media', 'כל הקבצים')}</option>
          <option value="video">{t('Video', 'וידאו')}</option>
          <option value="image">{t('Images', 'תמונות')}</option>
          <option value="audio">{t('Audio', 'שמע')}</option>
        </select>
      </div>
      {matches.length ? (
        <div className="library-grid">
          {matches.map((a) => {
            const src = safeMedia(a.url),
              type = assetsFilter(a.kind);
            return (
              <article className="panel asset" key={a.id}>
                <div className="media">
                  {type === 'video' ? (
                    <video controls preload="metadata" src={src} />
                  ) : type === 'image' ? (
                    <img loading="lazy" src={src} alt={a.name} />
                  ) : (
                    <>
                      <AudioLines size={36} />
                      <audio src={src} controls preload="metadata" />
                    </>
                  )}
                </div>
                <div className="asset-info">
                  <div className="section-head">
                    <h3 dir="auto">{a.name}</h3>
                    <a className="icon" title={t('Download', 'הורדה')} href={src} download={a.name}>
                      <Download size={16} />
                    </a>
                  </div>
                  <small>
                    {a.kind}
                    {a.metadata?.width ? ' · ' + a.metadata.width + ' × ' + a.metadata.height : ''}
                    {a.metadata?.duration ? ' · ' + Number(a.metadata.duration).toFixed(1) + 's' : ''}
                  </small>
                  <p dir="auto">{a.license}</p>
                </div>
              </article>
            );
          })}
        </div>
      ) : (
        <div className="empty tall">
          <span className="empty-icon">
            <Images size={24} />
          </span>
          <div>
            <strong>
              {data.assets.length
                ? t('No matches', 'אין תוצאות')
                : t('Your media library is empty', 'ספריית המדיה ריקה')}
            </strong>
            <p>
              {t(
                'Add footage, images, music or reference clips.',
                'ניתן להוסיף וידאו, תמונות, מוזיקה או סרטוני השראה.',
              )}
            </p>
          </div>
        </div>
      )}
      {adding && (
        <Modal title={t('Upload media', 'העלאת מדיה')} close={() => setAdding(false)}>
          <UploadForm done={() => setAdding(false)} />
        </Modal>
      )}
    </>
  );
}

function ReferenceForm({ done }: { done: () => void }) {
  const { data, busy, run, refresh } = useStudio(),
    t = useText();
  const [ids, setIds] = useState<string[]>([]),
    [name, setName] = useState(''),
    [upload, setUpload] = useState(false);
  const refs = data.assets.filter((a) => videoKinds.includes(a.kind));
  return (
    <div className="stack">
      <Field title={t('Profile name', 'שם הפרופיל')}>
        <input dir="auto" value={name} maxLength={120} onChange={(e) => setName(e.target.value)} />
      </Field>
      <h3>{t('Select up to four references', 'בחירה של עד ארבעה סרטוני השראה')}</h3>
      {refs.map((a) => (
        <label key={a.id} className="checkbox">
          <input
            type="checkbox"
            disabled={!ids.includes(a.id) && ids.length >= 4}
            checked={ids.includes(a.id)}
            onChange={(e) => setIds(e.target.checked ? [...ids, a.id] : ids.filter((id) => id !== a.id))}
          />
          {a.name}
        </label>
      ))}
      {upload ? (
        <div className="upload-inline">
          <UploadForm
            reference
            done={(a) => {
              setIds([...ids, a.id]);
              setUpload(false);
            }}
          />
        </div>
      ) : (
        <div>
          <button className="text-btn" disabled={ids.length >= 4} onClick={() => setUpload(true)}>
            <Plus size={15} />
            {t('Add reference video', 'הוספת סרטון השראה')}
          </button>
        </div>
      )}
      <p className="hint">
        {t(
          'The studio samples the first 90 seconds to estimate shot length, motion, contrast and dominant colors.',
          'האולפן דוגם עד 90 שניות להערכת אורך השוטים, התנועה, הניגודיות והצבעים.',
        )}
      </p>
      <div className="actions">
        <button
          className="btn primary"
          disabled={!name.trim() || !ids.length || busy || upload}
          onClick={() =>
            run(async () => {
              await api('styles/analyze', 'POST', { asset_ids: ids, name });
              await refresh();
              done();
            })
          }
        >
          <ScanEye size={16} />
          {busy ? t('Analyzing…', 'מנתח…') : t('Analyze and save', 'ניתוח ושמירה')}
        </button>
      </div>
    </div>
  );
}

function ProfileForm({ brand, record, done }: { brand: boolean; record: Dict; done: () => void }) {
  const { data, busy, run, refresh } = useStudio(),
    t = useText();
  const [draft, setDraft] = useState<Dict>(record);
  const update = (key: string, value: unknown) => setDraft((old) => ({ ...old, [key]: value }));
  const entry = (key: string, label: string, rows = 0) => (
    <Field title={label} key={key}>
      {rows ? (
        <textarea
          rows={rows}
          dir="auto"
          value={draft[key] || ''}
          onChange={(e) => update(key, e.target.value)}
        />
      ) : (
        <input
          dir="auto"
          maxLength={key === 'name' ? 120 : 300}
          required={key === 'name'}
          value={draft[key] || ''}
          onChange={(e) => update(key, e.target.value)}
        />
      )}
    </Field>
  );
  const colorKey = brand ? 'color' : 'accent';
  return (
    <form
      className="stack"
      onSubmit={(e) => {
        e.preventDefault();
        void run(async () => {
          await api(brand ? 'brands' : 'styles', 'POST', draft);
          await refresh();
          done();
        });
      }}
    >
      <div className="form-grid">
        {entry('name', t('Name', 'שם'))}
        <Field title={t('Accent color', 'צבע הדגשה')}>
          <input
            type="color"
            value={draft[colorKey] || draft.palette?.[0] || '#d9ef93'}
            onChange={(e) => update(colorKey, e.target.value)}
          />
        </Field>
        {brand ? (
          <>
            {entry('font', t('Font family', 'משפחת גופנים'))}
            {entry('voice', t('Preferred voice', 'קול מועדף'))}
            <Field title={t('Language', 'שפה')}>
              <select value={draft.language || 'auto'} onChange={(e) => update('language', e.target.value)}>
                <option value="auto">{t('Automatic', 'אוטומטית')}</option>
                <option value="en">English</option>
                <option value="he">עברית</option>
              </select>
            </Field>
            <Field title={t('Logo from library', 'לוגו מהספרייה')}>
              <select value={draft.logo_id || ''} onChange={(e) => update('logo_id', e.target.value)}>
                <option value="">{t('None', 'ללא')}</option>
                {data.assets
                  .filter((a) => imageKinds.includes(a.kind))
                  .map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.name}
                    </option>
                  ))}
              </select>
            </Field>
            {entry('audience', t('Audience', 'קהל יעד'))}
            {entry('writing_style', t('Writing style', 'סגנון כתיבה'))}
            {entry('products', t('Products', 'מוצרים'), 2)}
            {entry('cta', t('Call to action', 'קריאה לפעולה'), 2)}
            {entry('disclaimers', t('Required disclosures', 'הבהרות נדרשות'), 2)}
          </>
        ) : (
          <>
            {entry('pace', t('Pace', 'קצב'))}
            <Field title={t('Target shot length (s)', 'משך שוט רצוי בשניות')}>
              <input
                type="number"
                min="1"
                max="20"
                step=".1"
                value={draft.scene_seconds ?? Math.round(draft.scene_duration || 5)}
                onChange={(e) => update('scene_seconds', Number(e.target.value))}
              />
            </Field>
            {entry('camera', t('Camera movement', 'תנועת מצלמה'))}
            {entry('transition', t('Transitions', 'מעברים'))}
            {entry('music', t('Music direction', 'סגנון מוזיקה'))}
            {entry('visual_direction', t('Visual direction', 'בימוי חזותי'), 2)}
          </>
        )}
      </div>
      <div className="actions">
        <button className="btn primary" disabled={busy || !draft.name?.trim()}>
          <Save size={16} />
          {t('Save changes', 'שמירת שינויים')}
        </button>
      </div>
    </form>
  );
}

function Profiles({ brand }: { brand: boolean }) {
  const { data, busy, run, refresh } = useStudio(),
    t = useText();
  const [record, setRecord] = useState<Dict | null>(null),
    [remove, setRemove] = useState<Dict | null>(null),
    [analyze, setAnalyze] = useState(false);
  const [preferred, setPreferred] = useState(getStored('style_id', ''));
  const group = brand ? 'brands' : 'styles',
    items = data[group];
  const label = brand ? t('Brand kits', 'ערכות מותג') : t('Style DNA', 'פרופילי סגנון');
  return (
    <>
      <PageHead
        title={label}
        sub={
          brand
            ? t('Save brand details for the director.', 'שמירת הנחיות המותג עבור הבמאי.')
            : t(
                'Measure the rhythm and palette of reference videos.',
                'מדידת הקצב והצבעוניות של סרטוני השראה.',
              )
        }
      >
        <div className="actions">
          {!brand && (
            <button className="btn" onClick={() => setAnalyze(true)}>
              <ScanEye size={16} />
              {t('Analyze reference', 'ניתוח סרטון')}
            </button>
          )}
          <button
            className="btn primary"
            onClick={() =>
              setRecord(brand ? { color: '#e6f49a' } : { accent: '#e6f49a', scene_seconds: 5 })
            }
          >
            <Plus size={16} />
            {brand ? t('New kit', 'ערכה חדשה') : t('New profile', 'פרופיל חדש')}
          </button>
        </div>
      </PageHead>
      {items.length ? (
        <div className="library-grid">
          {items.map((item) => (
            <article key={item.id} className="panel profile">
              <div className="section-head">
                <h2 dir="auto">{item.name}</h2>
                <span className="swatches">
                  {(item.palette || [item.color || item.accent])
                    .filter(Boolean)
                    .map((color: string, i: number) => (
                      <i key={i} style={{ backgroundColor: color }} />
                    ))}
                </span>
              </div>
              <p dir="auto">
                {(brand
                  ? [item.audience, item.writing_style, item.language]
                  : [item.pace, item.camera, item.transition]
                )
                  .filter(Boolean)
                  .join(' · ')}
              </p>
              {item.references?.map((r: Dict) => (
                <div className="measure" key={r.asset_id}>
                  <strong>{data.assets.find((a) => a.id === r.asset_id)?.name}</strong>
                  <small>
                    {r.average_shot_seconds}s {t('per shot', 'לשוט')} · {r.cut_candidates?.length || 0}{' '}
                    {t('possible cuts', 'חיתוכים אפשריים')}
                  </small>
                  <small>
                    {t('Motion', 'תנועה')} {r.motion} · {t('Luma', 'בהירות')} {r.luma} ·{' '}
                    {t('Contrast', 'ניגודיות')} {r.contrast}
                  </small>
                  {Array.isArray(r.palette) && (
                    <div style={{ display:'flex', gap:5 }}>
                      {r.palette.filter((c:string) => /^#[0-9a-f]{6}$/i.test(c)).map((c:string,i:number) =>
                        <span key={i} title={c} style={{ display:'block', width:38, height:18, backgroundColor:c, borderRadius:4 }} />)}
                    </div>
                  )}
                  {r.audio?.present && !r.audio.silent && (
                    <small dir="ltr">{r.audio.rms_dbfs} dBFS RMS · {r.audio.dynamic_range_db} dB {t('range', 'טווח')} · {r.audio.transients_per_second} {t('transients/s', 'שיאים בשנייה')}</small>
                  )}
                </div>
              ))}
              {!brand && (
                <label className="checkbox">
                  <input
                    type="checkbox"
                    checked={preferred === item.id}
                    onChange={(e) => {
                      const value = e.target.checked ? item.id : '';
                      store('style_id', value);
                      setPreferred(value);
                    }}
                  />
                  {t('Default on this device', 'ברירת מחדל במכשיר זה')}
                </label>
              )}
              <div className="actions">
                <button className="btn" onClick={() => setRecord(item)}>
                  <Pencil size={14} />
                  {t('Edit', 'עריכה')}
                </button>
                <button
                  className="icon"
                  aria-label={t('Duplicate', 'שכפול')}
                  title={t('Duplicate', 'שכפול')}
                  onClick={() =>
                    setRecord({
                      ...item,
                      id: undefined,
                      name: item.name.slice(0, 108) + t(' · Copy', ' · עותק'),
                    })
                  }
                >
                  <Copy size={16} />
                </button>
                <button
                  className="icon destructive"
                  aria-label={t('Delete', 'מחיקה')}
                  title={t('Delete', 'מחיקה')}
                  onClick={() => setRemove(item)}
                >
                  <Trash2 size={16} />
                </button>
              </div>
            </article>
          ))}
        </div>
      ) : (
        <div className="empty tall">
          <span className="empty-icon">{brand ? <Image size={24} /> : <Waves size={24} />}</span>
          <div>
            <strong>
              {brand
                ? t('No brand kits yet', 'עדיין אין ערכות מותג')
                : t('No saved styles yet', 'עדיין אין סגנונות שמורים')}
            </strong>
            <p>
              {t(
                'Saved profiles are available in Advanced settings.',
                'הפרופילים השמורים יופיעו בהגדרות המתקדמות.',
              )}
            </p>
          </div>
        </div>
      )}
      {record && (
        <Modal wide title={label} close={() => setRecord(null)}>
          <ProfileForm brand={brand} record={record} done={() => setRecord(null)} />
        </Modal>
      )}
      {analyze && (
        <Modal title={t('Analyze reference', 'ניתוח סרטון')} close={() => setAnalyze(false)}>
          <ReferenceForm done={() => setAnalyze(false)} />
        </Modal>
      )}
      {remove && (
        <Modal title={t('Delete profile?', 'למחוק את הפרופיל?')} close={() => setRemove(null)}>
          <p dir="auto">{remove.name}</p>
          <button
            className="btn danger"
            disabled={busy}
            onClick={() =>
              run(async () => {
                await api(group + '/' + remove.id, 'DELETE');
                if (remove.id === preferred) {
                  store('style_id', '');
                  setPreferred('');
                }
                await refresh();
                setRemove(null);
              })
            }
          >
            {t('Delete', 'מחיקה')}
          </button>
        </Modal>
      )}
    </>
  );
}

export function Brands() {
  return <Profiles brand />;
}
export function Styles() {
  return <Profiles brand={false} />;
}

export function Settings() {
  const { data, busy, run, notify, refresh, theme, he, toggleTheme, toggleLanguage } = useStudio(),
    t = useText();
  const [draft, setDraft] = useState<Dict>(data.settings);
  const [tests, setTests] = useState<Dict>({});
  useEffect(() => {
    if (!draft.name && data.settings.name) setDraft(data.settings);
  }, [data.settings]);
  const change = (key: string, value: unknown) => setDraft((prev) => ({ ...prev, [key]: value }));
  return (
    <>
      <PageHead
        title={t('Settings', 'הגדרות')}
        sub={t('Choose defaults for this workspace.', 'בחירת הגדרות ברירת מחדל לסביבת העבודה.')}
      />
      <div className="settings-grid">
        <form
          className="stack panel pad"
          onSubmit={(e) => {
            e.preventDefault();
            void run(async () => {
              await api('settings', 'POST', { ...draft, theme, language: he ? 'he' : 'en' });
              await refresh();
              notify(t('Settings saved.', 'ההגדרות נשמרו.'));
            });
          }}
        >
          <h2>{t('Production defaults', 'ברירות מחדל להפקה')}</h2>
          <Field title={t('Studio name', 'שם האולפן')}>
            <input
              required
              maxLength={100}
              dir="auto"
              value={draft.name || ''}
              onChange={(e) => change('name', e.target.value)}
            />
          </Field>
          <Field title={t('Production mode', 'מצב הפקה')}>
            <select
              value={draft.default_mode || 'demo'}
              onChange={(e) => change('default_mode', e.target.value)}
            >
              {['demo', 'economy', 'balanced', 'cinematic', 'custom'].map((m) => (
                <option key={m} value={m}>
                  {m === 'demo' ? t('Local demo', 'הדגמה מקומית') : m[0].toUpperCase() + m.slice(1)}
                </option>
              ))}
            </select>
          </Field>
          <Field title={t('Creative preset', 'סגנון עריכה')}>
            <select
              value={draft.default_style || presets[0]}
              onChange={(e) => change('default_style', e.target.value)}
            >
              {presets.map((p) => (
                <option key={p}>{p}</option>
              ))}
            </select>
          </Field>
          <div className="form-grid">
            <Field title={t('Duration (seconds)', 'משך בשניות')}>
              <input
                type="number"
                required
                min="5"
                max="180"
                value={draft.default_duration ?? 30}
                onChange={(e) => change('default_duration', Number(e.target.value))}
              />
            </Field>
            <Field title={t('Project cap (USD)', 'תקרה לפרויקט בדולרים')}>
              <input
                type="number"
                required
                min="0"
                step=".01"
                value={draft.budget_usd ?? 0}
                onChange={(e) => change('budget_usd', Number(e.target.value))}
              />
            </Field>
          </div>
          <p className="hint">
            {t(
              'The server also enforces project, daily and monthly limits. A zero limit blocks paid generation.',
              'השרת אוכף גם תקרות לפרויקט, ליום ולחודש. ערך אפס חוסם הפקה בתשלום.',
            )}
          </p>
          <div className="actions">
            <button className="btn primary" disabled={busy}>
              <Save size={16} />
              {t('Save defaults', 'שמירת הגדרות')}
            </button>
          </div>
          <hr />
          <h2>{t('Appearance', 'מראה')}</h2>
          <div className="actions">
            <button type="button" className="btn" onClick={toggleTheme}>
              {theme === 'light'
                ? t('Use dark theme', 'מעבר למצב כהה')
                : t('Use light theme', 'מעבר למצב בהיר')}
            </button>
            <button type="button" className="btn" onClick={toggleLanguage}>
              {he ? 'English' : 'עברית'}
            </button>
          </div>
        </form>
        <section className="panel pad stack">
          <h2>{t('Provider connections', 'חיבורים לספקים')}</h2>
          <p className="hint">
            {t(
              'Configure credentials in the server’s .env file and restart the studio. Connection tests use read-only requests.',
              'את מפתחות הגישה מגדירים בקובץ ‎.env בשרת ואז מפעילים מחדש את האולפן. בדיקות החיבור משתמשות בקריאה בלבד.',
            )}
          </p>
          {data.providers.map((p) => (
            <div className="provider" key={p.id}>
              <div className="section-head">
                <h3>
                  <i className={'dot ' + (p.configured ? '' : 'off')} />
                  {p.name}
                </h3>
                <span className="muted">
                  {p.configured ? t('Configured', 'מוגדר') : t('Unavailable', 'לא זמין')}
                </span>
              </div>
              <small>{p.operations?.join(' · ')}</small>
              {p.configured ? (
                <button
                  className="text-btn"
                  disabled={busy}
                  onClick={() =>
                    run(async () => {
                      const result = await api('providers/' + p.id + '/test', 'POST', {});
                      setTests((old) => ({ ...old, [p.id]: result }));
                    })
                  }
                >
                  {t('Test connection', 'בדיקת חיבור')}
                </button>
              ) : (
                <code>
                  {
                    { openai: 'OPENAI_API_KEY', runway: 'RUNWAYML_API_SECRET', pexels: 'PEXELS_API_KEY' }[
                      p.id as string
                    ]
                  }
                </code>
              )}
              {tests[p.id] && (
                <div className={tests[p.id].ok ? 'success' : 'error'} role="status">
                  {tests[p.id].ok ? <Check size={16} /> : <X size={16} />}
                  {tests[p.id].detail}
                </div>
              )}
            </div>
          ))}
        </section>
      </div>
    </>
  );
}

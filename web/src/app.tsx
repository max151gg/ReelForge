import React, { useEffect, useState, useRef, useCallback } from 'react';
import { createRoot } from 'react-dom/client';
import {
  PanelLeft,
  Clapperboard,
  FolderOpen,
  Images,
  Palette,
  SwatchBook,
  Settings2,
  Sun,
  Moon,
  Languages,
  Menu,
  X,
  ChevronRight,
  HardDrive,
  AlertCircle,
} from 'lucide-react';
import { Studio, blank, api, getStored, store, useStudio, useText, active, Bootstrap } from './studio';
import { Desk } from './desk';
import { Projects, Editor } from './projects';
import { Assets, Styles, Brands, Settings } from './libraries';
const nav = [
  ['studio', 'Production studio', 'אולפן הפקה', Clapperboard],
  ['projects', 'Projects', 'פרויקטים', FolderOpen],
  ['assets', 'Asset library', 'ספריית מדיה', Images],
  ['styles', 'Style DNA', 'פרופילי סגנון', SwatchBook],
  ['brands', 'Brand kits', 'ערכות מותג', Palette],
  ['settings', 'Settings', 'הגדרות', Settings2],
] as const;
function Shell() {
  const { data, route, he, ready, toggleTheme, toggleLanguage, theme } = useStudio(),
    t = useText();
  const [mobile, setMobile] = useState(false);
  useEffect(() => setMobile(false), [route]);
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [route]);
  const view = route.split('/')[0],
    project = view === 'projects' && route.split('/')[1],
    current = nav.find((i) => i[0] === view) || nav[0];
  const name = data.name || 'ReelForge AI',
    local = data.providers.find((p) => p.id === 'local');
  const navItem = (i: (typeof nav)[number]) => (
    <a
      key={i[0]}
      href={'#/' + i[0]}
      aria-current={i[0] === view ? 'page' : undefined}
      onClick={() => setMobile(false)}
      className={'nav-item ' + (i[0] === view ? 'selected' : '')}
    >
      {React.createElement(i[3], { size: 18 })}
      <span>{he ? i[2] : i[1]}</span>
      {i[0] === 'projects' && data.projects.length > 0 && <small>{data.projects.length}</small>}
    </a>
  );
  return (
    <div className="shell">
      {mobile && (
        <button
          className="scrim"
          aria-label={t('Close navigation', 'סגירת ניווט')}
          onClick={() => setMobile(false)}
        />
      )}
      <aside className={'sidebar ' + (mobile ? 'open' : '')}>
        <a href="#/studio" className="logo" aria-label={name}>
          <img src="/static/mark.svg" alt="" />
          <strong dir="auto">
            {name === 'ReelForge AI' ? (
              <>
                ReelForge <em>AI</em>
              </>
            ) : (
              name
            )}
          </strong>
        </a>
        <div className="nav-label">{t('Workspace', 'סביבת עבודה')}</div>
        <nav aria-label={t('Workspace', 'סביבת עבודה')}>{nav.slice(0, 3).map(navItem)}</nav>
        <div className="nav-label">{t('Creative tools', 'כלי יצירה')}</div>
        <nav aria-label={t('Creative tools', 'כלי יצירה')}>{nav.slice(3, 5).map(navItem)}</nav>
        <div className="side-bottom">
          {navItem(nav[5])}
          <div className="machine">
            <span className="machine-icon">
              <HardDrive size={18} />
            </span>
            <span>
              <b>{t('Local workspace', 'סביבה מקומית')}</b>
              <small>
                <i className={'dot ' + (ready ? '' : 'off')} />
                {ready ? t('Connected', 'מחובר') : t('Connecting', 'מתחבר')}
              </small>
            </span>
          </div>
        </div>
      </aside>
      <div className="main">
        <header className="topbar">
          <div className="crumb">
            <button
              className="icon mobile-only"
              aria-label={t('Open navigation', 'פתיחת ניווט')}
              onClick={() => setMobile(!mobile)}
            >
              <Menu />
            </button>
            <PanelLeft size={16} className="desktop-only" />
            <span>{t('Workspace', 'סביבת עבודה')}</span>
            <ChevronRight size={12} />
            <b>{project ? t('Project editor', 'עורך פרויקט') : he ? current[2] : current[1]}</b>
          </div>
          <div className="tools">
            {local && (
              <span className="online">
                <i className={'dot ' + (local.configured ? '' : 'off')} />
                {local.configured
                  ? t('Local engine online', 'המנוע המקומי מחובר')
                  : t('Local engine offline', 'המנוע המקומי מנותק')}
              </span>
            )}
            <button
              className="icon"
              onClick={toggleLanguage}
              aria-label={t('Switch to Hebrew', 'Switch to English')}
              title={t('עברית', 'English')}
            >
              <Languages size={17} />
            </button>
            <button
              className="icon"
              aria-label={t('Toggle theme', 'החלפת ערכת נושא')}
              title={t('Toggle theme', 'החלפת ערכת נושא')}
              onClick={toggleTheme}
            >
              {theme === 'dark' ? <Sun size={17} /> : <Moon size={17} />}
            </button>
          </div>
        </header>
        <main id="workspace" key={route}>
          {view === 'studio' ? (
            <Desk />
          ) : view === 'projects' ? (
            project ? (
              <Editor id={project} />
            ) : (
              <Projects />
            )
          ) : view === 'assets' ? (
            <Assets />
          ) : view === 'styles' ? (
            <Styles />
          ) : view === 'brands' ? (
            <Brands />
          ) : view === 'settings' ? (
            <Settings />
          ) : (
            <Desk />
          )}
        </main>
      </div>
    </div>
  );
}
function readRoute() {
  return location.hash.replace(/^#\/?/, '') || 'studio';
}
function App() {
  const [data, setData] = useState<Bootstrap>(blank),
    [ready, setReady] = useState(false),
    [route, setRoute] = useState(readRoute);
  const [theme, setTheme] = useState(() => getStored('theme', 'dark')),
    [lang, setLang] = useState(() => getStored('language', 'en'));
  const [err, setErr] = useState(''),
    [message, setMessage] = useState(''),
    [jobs, setJobs] = useState(0);
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined),
    first = useRef(true);
  const refresh = useCallback(async () => {
    const d = await api('bootstrap');
    setData({ ...blank, ...d });
    setReady(true);
    setErr('');
    if (first.current) {
      first.current = false;
      if (!getStored('theme', '')) setTheme(d.settings?.theme || 'dark');
      if (!getStored('language', '')) setLang(d.settings?.language === 'he' ? 'he' : 'en');
    }
  }, []);
  useEffect(() => {
    refresh().catch((e) => setErr(e.message));
    const h = () => setRoute(readRoute());
    window.addEventListener('hashchange', h);
    return () => window.removeEventListener('hashchange', h);
  }, [refresh]);
  useEffect(() => {
    if (!data.projects.some(active) && ready) return;
    let live = true;
    const tid = setInterval(() => {
      if (live) refresh().catch((e) => setErr(e.message));
    }, 3500);
    return () => {
      live = false;
      clearInterval(tid);
    };
  }, [data.projects, ready, refresh]);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === 'he' ? 'rtl' : 'ltr';
  }, [theme, lang]);
  useEffect(() => {
    document.title =
      (nav.find((v) => v[0] === route.split('/')[0])?.[lang === 'he' ? 2 : 1] || 'Studio') +
      ' · ' +
      data.name;
  }, [route, data.name, lang]);
  const notify = (msg: string) => {
    setMessage(msg);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setMessage(''), 7000);
  };
  const run = async (fn: () => Promise<void>) => {
    setJobs((n) => n + 1);
    try {
      await fn();
    } catch (e) {
      notify(e instanceof Error ? e.message : String(e));
    } finally {
      setJobs((n) => n - 1);
    }
  };
  const pref = (key: 'language' | 'theme', value: string) => {
    store(key, value);
    key === 'theme' ? setTheme(value) : setLang(value);
    void run(async () => {
      await api('settings', 'POST', { [key]: value });
      await refresh();
    });
  };
  return (
    <Studio.Provider
      value={{
        data,
        he: lang === 'he',
        route,
        ready,
        refresh,
        notify,
        run,
        busy: jobs > 0,
        go: (p) => {
          location.hash = '/' + p;
        },
        theme,
        toggleTheme: () => pref('theme', theme === 'dark' ? 'light' : 'dark'),
        toggleLanguage: () => pref('language', lang === 'en' ? 'he' : 'en'),
      }}
    >
      <Shell />
      {err && (
        <div role="alert" className="offline">
          <AlertCircle size={16} />
          {lang === 'he' ? 'אין חיבור לשרת.' : 'Cannot reach the studio server.'}{' '}
          <button onClick={() => refresh().catch((e) => setErr(e.message))}>
            {lang === 'he' ? 'ניסיון נוסף' : 'Reconnect'}
          </button>
        </div>
      )}
      {message && (
        <div role="status" className="toast">
          <span>{message}</span>
          <button
            className="icon"
            onClick={() => setMessage('')}
            aria-label={lang === 'he' ? 'סגירה' : 'Dismiss'}
          >
            <X size={15} />
          </button>
        </div>
      )}
    </Studio.Provider>
  );
}
createRoot(document.getElementById('root')!).render(<App />);

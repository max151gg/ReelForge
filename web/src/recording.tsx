import { useRef, useState } from 'react';
import { api, Dict, Modal, useStudio, useText } from './studio';

export function Recording({ scene, language, apply }: {
  scene: Dict; language: string; apply: (patch: Dict) => void;
}) {
  const { data, run, busy } = useStudio();
  const t = useText();
  const [track, setTrack] = useState<Dict[] | null>(null);
  const [waiting, setWaiting] = useState(false);
  const player = useRef<HTMLAudioElement>(null);
  const asset = data.assets.find((a) => a.id === scene.voice_id);
  if (!asset) return null;
  const transcript = track?.map((w) => w.text.trim()).join(' ') || '';
  const invalid = track?.some((w, i) =>
    !w.text.trim() || !Number.isFinite(w.start) || !Number.isFinite(w.end) ||
    w.start < 0 || w.end - w.start < .009 || w.end > asset.metadata.duration + .005 ||
    (i > 0 && w.start < track[i-1].end));
  const patch = (i: number, changes: Dict) =>
    setTrack((prev) => prev?.map((word, j) => j === i ? { ...word, ...changes } : word) || null);
  return (
    <>
      <audio src={asset.url} controls preload="metadata" style={{ width: '100%' }} />
      {data.transcription ? (
        <button className="btn" disabled={busy || waiting} onClick={() => run(async () => {
          setWaiting(true);
          try {
            const result = await api('assets/' + asset.id + '/transcribe', 'POST', { language });
            setTrack(result.words);
          } finally {
            setWaiting(false);
          }
        })}>
          {waiting ? t('Transcribing locally…', 'תמלול מקומי…') : t('Transcribe recording', 'תמלול הקלטה')}
        </button>
      ) : (
        <p className="hint">{t('Local speech model unavailable. Enter the transcript under Scene for estimated timing.',
          'מודל הדיבור המקומי אינו זמין. הזינו טקסט בסצנה לתזמון משוער.')}</p>
      )}
      {scene.words?.length > 0 && (
        <button className="text-btn" onClick={() => setTrack(scene.words)}>
          {t('Review word timings', 'עריכת תזמון המילים')} · {scene.words.length}
        </button>
      )}
      {track && (
        <Modal wide title={t('Review transcript', 'בדיקת התמלול')} close={() => setTrack(null)}>
          <p className="hint">{t('Check the words against the recording. Times are in seconds from the start of the take.',
            'בדקו את המילים מול ההקלטה. התזמון בשניות מתחילת ההקלטה.')}</p>
          <audio ref={player} src={asset.url} controls preload="metadata" style={{ width:'100%' }} />
          <p dir="auto">{transcript}</p>
          <div className="timing-table">
            <div className="timing-row hint">
              <span>#</span><span>{t('Word', 'מילה')}</span><span>{t('Start', 'התחלה')}</span><span>{t('End', 'סיום')}</span>
            </div>
            {track.map((word, i) => (
              <div key={i} className="timing-row">
                <button className="text-btn" aria-label={t('Play from word ', 'נגינה ממילה ') + (i+1)}
                  onClick={() => {
                    if (player.current && Number.isFinite(word.start)) {
                      player.current.currentTime = Math.max(0, word.start - .09);
                      void player.current.play();
                    }
                  }}>▶</button>
                <div>
                  <input dir="auto" value={word.text} aria-label={t('Word ', 'מילה ') + (i+1)}
                    onChange={(e) => patch(i, {text:e.target.value})} />
                  {word.text.trim().includes(' ') && word.end-word.start > .04 && (
                    <button className="text-btn" onClick={() => {
                      const [first,...rest]=word.text.trim().split(/\s+/);
                      const middle=Math.round((word.start+word.end)*500)/1000;
                      setTrack([...track.slice(0,i),{...word,text:first,end:middle},
                        {...word,text:rest.join(' '),start:middle},...track.slice(i+1)]);
                    }}>{t('Split timing','פיצול תזמון')}</button>
                  )}
                </div>
                {['start','end'].map((key) => <input type="number" key={key} step=".01" min="0"
                  aria-label={key + ' ' + (i+1)} dir="ltr" value={word[key] ?? ''}
                  onChange={(e) => patch(i, {[key]: e.target.value === '' ? null : Number(e.target.value)})} />)}
              </div>
            ))}
          </div>
          {invalid && <p className="error">{t('Check blank words, overlapping times or recording length.',
            'בדקו מילים ריקות, זמנים חופפים או את אורך ההקלטה.')}</p>}
          {transcript.length > 1200 && <p className="error">{t('Split this recording into shorter scenes first.',
            'חלקו את ההקלטה לסצנות קצרות יותר.')}</p>}
          <div className="modal-actions">
            <button className="btn" onClick={() => setTrack(null)}>{t('Cancel', 'ביטול')}</button>
            <button className="btn primary" disabled={invalid || transcript.length > 1200}
              onClick={() => { apply({narration:transcript, words:track}); setTrack(null); }}>
              {t('Use transcript and timings', 'החלת תמלול ותזמון')}
            </button>
          </div>
        </Modal>
      )}
    </>
  );
}

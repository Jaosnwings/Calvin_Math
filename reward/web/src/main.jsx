import { useCallback, useEffect, useId, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import Buddy from './Buddy.jsx'
import Coins from './Coins.jsx'
import Guide from './Guide.jsx'
import Tabs from './Tabs.jsx'
import './style.css'

const pad = n => String(n).padStart(2, '0')
const slash = s => s.replaceAll('-', '/')

async function api(method, path, body) {
  let r
  try {
    r = await fetch('/api/' + path, { method, headers: body ? { 'Content-Type': 'application/json' } : {}, body: body && JSON.stringify(body) })
  } catch { throw Object.assign(new Error('連不到網站，請確認網路'), { code: 0 }) }
  const d = await r.json().catch(() => ({}))
  if (!r.ok) throw Object.assign(new Error(d.error || '出錯了，請再試一次'), { code: r.status })
  return d
}

function App() {
  const [s, setS] = useState(null)
  const [login, setLogin] = useState(false)
  const [msg, setMsg] = useState('')
  const [busy, setBusy] = useState(false)
  const [tab, setTab] = useState('log')
  const skew = useRef(0)
  const seq = useRef(0)
  const writing = useRef(0)

  const call = useCallback(async (method, path, body, ok) => {
    const quiet = method === 'GET'
    if (quiet && writing.current) return null   // 寫入中不輪詢，免得蓋掉按鈕的結果
    const n = ++seq.current
    if (!quiet) { writing.current++; setBusy(true) }
    try {
      const d = await api(method, path, body)
      if (d.now) skew.current = d.now * 1000 - Date.now()
      if (n === seq.current) { setS(d); setLogin(false) }
      if (!quiet) setMsg(ok || '')
      return d
    } catch (e) {
      if (e.code === 401) { setS(null); setLogin(true) } else setMsg(e.message)
      return null
    } finally { if (!quiet) { writing.current--; setBusy(false) } }
  }, [])

  const load = useCallback(() => call('GET', 'state'), [call])
  useEffect(() => {
    load()
    const t = setInterval(() => document.hidden || load(), 15000)
    const v = () => document.hidden || load()
    document.addEventListener('visibilitychange', v)
    return () => { clearInterval(t); document.removeEventListener('visibilitychange', v) }
  }, [load])
  useEffect(() => { if (!msg) return; const t = setTimeout(() => setMsg(''), 6000); return () => clearTimeout(t) }, [msg])

  if (login) return <Login done={load} />
  if (!s) return <main className="login"><p>{msg || '開門中…'}</p>{msg && <button className="btn" onClick={load}>再試一次</button>}</main>
  const parent = s.role === 'parent'
  const out = async () => {
    writing.current++; seq.current++   // 已送出的回應一律不再套用
    await api('POST', 'logout', {}).catch(() => {})
    writing.current--; seq.current++; setS(null); setTab('log'); setLogin(true)
  }
  const waiting = s.plays.filter(p => p.state === 'wait').length
  // 換身分登入後，原本停的分頁可能不存在（孩子沒有審核、約定）
  const cur = !parent && (tab === 'review' || tab === 'rules') ? 'log' : tab
  const tabs = [
    { key: 'guide', label: '價目表' }, { key: 'log', label: '存摺' },
    ...parent ? [{ key: 'review', label: '審核', badge: waiting > 0 && waiting }, { key: 'rules', label: '約定' }] : []]
  // 面板一直掛著，切走只是藏起來，填到一半的表單不會不見
  const panel = (k, children) => <div role="tabpanel" id={'main-panel-' + k} aria-labelledby={'main-tab-' + k} className={'panel-' + k} hidden={cur !== k}>{children}</div>
  return <>
    <main>
      <Hero s={s} call={call} load={load} busy={busy} skew={skew} />
      <div className="bar"><div className="wrap">
        <Tabs name="main" label="價目表和存摺" tabs={tabs} value={cur} onChange={setTab} panel={k => 'main-panel-' + k} /></div></div>
      <div className="panels">
        {panel('guide', <Guide s={s} />)}
        {panel('log', cur === 'log' && <History s={s} parent={parent} call={call} busy={busy} />)}
        {parent && panel('review', <Review s={s} call={call} busy={busy} />)}
        {parent && panel('rules', <Rules s={s} call={call} busy={busy} />)}
      </div>
    </main>
    <footer><button className="link" onClick={out}>登出（現在是{parent ? '家長' : '孩子'}）</button></footer>
    {msg && <div className="toast" role="status">{msg}</div>}
  </>
}

function Login({ done }) {
  const [pin, setPin] = useState('')
  const [err, setErr] = useState('')
  const go = async e => {
    e.preventDefault()
    try { await api('POST', 'login', { pin }); setErr(''); done() } catch (x) { setErr(x.message); setPin('') }
  }
  return <main className="login"><Buddy mood="hi" />
    <form className="card" onSubmit={go}><h1>電動時間銀行</h1>
      <label>密碼<input id="pin" type="password" autoComplete="current-password" value={pin} onChange={e => setPin(e.target.value)} autoFocus required /></label>
      {err && <p className="err" role="alert">{err}</p>}
      <button className="btn go">進入</button></form></main>
}

function useClock(on) {
  const [, tick] = useState(0)
  useEffect(() => { if (!on) return; const t = setInterval(() => tick(n => n + 1), 500); return () => clearInterval(t) }, [on])
}

function Hero({ s, call, load, busy, skew }) {
  const [show, setShow] = useState(null)     // 收取中，大數字正在跳
  const big = useRef(null)
  const run = s.plays.find(p => p.state === 'run')
  const wait = s.plays.filter(p => p.state === 'wait')
  useClock(!!run)
  const sec = run ? Math.max(0, Math.floor((Date.now() + skew.current) / 1000 - run.started_at)) : 0
  const full = run ? run.max_minutes * 60 : 0
  const left = Math.max(0, full - sec)
  const over = !!run && left === 0
  useEffect(() => { if (over) load() }, [over, load])
  const bal = run ? Math.ceil(left / 60) : show ?? s.balance
  const parent = s.role === 'parent', can = s.balance
  const collect = !can && s.coins > s.debt     // 收取之後才有得玩
  const weekday = new Date(s.today + 'T12:00:00').getDay() % 6 !== 0

  return <header>
    <h1 className="wrap">電動時間銀行</h1>
    <div className="wrap top">
      <div>
        <p className="big" ref={big} tabIndex={-1}><b>{bal}</b> 分鐘可以用</p>
        <p className="used">已經用了 {s.used_total} 分鐘</p>
        {parent && s.debt > 0 && <p className="tag">多用了 {s.debt} 分鐘，之後加的時間會先補上</p>}
        {s.frozen > 0 && <p className="tag lock">訂正完還有 {s.frozen} 分鐘</p>}
        {wait.length > 0 && <p className="tag">{wait.reduce((t, p) => t + p.used, 0)} 分鐘等家長審核</p>}</div>
      <div>
        <Coins s={s} call={call} busy={busy} running={!!run} setShow={setShow} big={big} />
        <div className="card play">
        {run ? <>
          <h2>遊戲中</h2><p className="clock" role="timer">{Math.floor(sec / 60)}:{pad(sec % 60)}</p>
          <p>還可以玩 {Math.floor(left / 60)} 分 {pad(left % 60)} 秒，用完會自動結束。</p>
          <button className="btn stop" disabled={busy} onClick={() => call('POST', 'stop', {}, '結束了！已送給家長審核。')}>結束</button>
        </> : <>
          <h2>{can ? '準備好了嗎？' : !collect ? '先來存時間！' : parent ? '等孩子收取後才能開始' : '先收取新時間！'}</h2>
          <p>{can ? `最多可以玩 ${can} 分鐘。玩完要按結束。` : !collect ? '考卷達標就會長出新的積木。' : parent ? '孩子按了收取，時間才能用。' : '先按上面的收取按鈕。'}{can > 0 && weekday && '今天是平日，約定是假日使用。'}</p>
          <button className="btn go" disabled={busy || !can} onClick={() => call('POST', 'start', {}, '開始計時！')}>開始</button>
        </>}
      </div></div>
    </div>
    <Scene face={s.face} bal={bal} unit={5} mood={run ? 'play' : bal ? 'hi' : 'zero'} />
  </header>
}

const COLORS = ['#ff7a2f', '#ffcf33', '#22b8a6', '#ff5f8f', '#7a5cff']
function Scene({ bal, unit, mood, face }) {
  const n = Math.ceil(bal / unit), show = Math.min(n, 50)
  const cols = Array.from({ length: Math.ceil(show / 5) }, (_, c) => Array.from({ length: Math.min(5, show - c * 5) }, (_, i) => c * 5 + i))
  return <div className="scene"><div className="wrap">
    <Buddy mood={mood} face={face} />
    <div className="tower" aria-hidden="true">{cols.map((c, k) => <div key={k}>{c.map(i => <i key={i} style={{ '--c': COLORS[k % 5] }} />)}</div>)}</div>
  </div><div className="ground"><p className="wrap">{n ? `一塊積木是 ${unit} 分鐘${n > 50 ? `，後面還有 ${n - 50} 塊` : ''}` : '還沒有積木，考卷達標就會蓋起來'}</p></div></div>
}

function Review({ s, call, busy }) {
  const wait = s.plays.filter(p => p.state === 'wait')
  return <section className="review"><div className="wrap"><h2>等你審核</h2>
    {wait.length === 0 && <p>目前沒有要審核的使用時間。</p>}
    <AddPlay call={call} busy={busy} />
    {wait.map(p => <ReviewRow key={p.id} p={p} call={call} busy={busy} />)}</div></section>
}
function AddPlay({ call, busy }) {
  const [m, setM] = useState(null)
  if (m === null) return <button className="btn" onClick={() => setM('')}>忘了按開始？補登使用時間</button>
  const go = async e => { e.preventDefault(); if (await call('POST', 'plays', { minutes: Number(m) }, `已扣 ${Number(m)} 分鐘。`)) setM(null) }
  return <form className="card rev" onSubmit={go}><p><b>補登剛剛玩的時間</b><br />存檔就直接扣款</p>
    <label>玩了幾分鐘<input id="late" type="number" inputMode="numeric" min="1" max="1440" value={m} onChange={e => setM(e.target.value)} required /></label>
    <div className="acts"><button className="btn go" disabled={busy}>扣款</button><button type="button" className="btn" onClick={() => setM(null)}>取消</button></div></form>
}
function ReviewRow({ p, call, busy, done }) {
  const [m, setM] = useState(String(p.approved_minutes ?? p.used))
  const uid = useId()     // 同一筆在審核和存摺各有一份表單
  const go = async e => { e.preventDefault(); if (await call('PUT', 'plays/' + p.id, { minutes: Number(m) }, `已扣 ${Number(m)} 分鐘。`)) done?.() }
  return <form className="card rev" onSubmit={go}>
    <p><b>{slash(p.day)} 開始</b><br />計時 {p.used} 分鐘</p>
    <label>實際扣幾分鐘<input id={uid} type="number" inputMode="numeric" min="0" max="1440" value={m} onChange={e => setM(e.target.value)} required /></label>
    <button className="btn go" disabled={busy}>{p.state === 'done' ? '更新' : '核准扣款'}</button></form>
}

const WEEK = '日一二三四五六'
const weekOf = d => WEEK[new Date(d + 'T12:00:00').getDay()]

function History({ s, parent, call, busy }) {
  const [edit, setEdit] = useState(null)
  const [sel, setSel] = useState(null)     // null：跟著最新的日期
  const nm = (l, c) => l.find(x => x.code === c)?.name
  const pass = k => s.kinds.find(x => x.code === k).pass_score
  const total = x => (x.corrected_at ? x.minutes : 0) + Object.values(x.rewards).reduce((t, n) => t + n, 0)
  const rows = [...s.scores.map(x => ({ ...x, t: x.exam_date, at: x.created_at, k: 's' })), ...s.plays.map(x => ({ ...x, t: x.day.slice(0, 10), at: x.started_at, k: 'p' })),
    ...s.bonuses.map(x => ({ ...x, t: x.day, at: x.created_at, k: 'b' }))]
    .sort((a, b) => b.t.localeCompare(a.t) || b.at - a.at)
  const days = [...new Set(rows.map(x => x.t))]
  const day = days.includes(sel) ? sel : days[0]
  const short = d => `${slash(d.slice(0, 4) === s.today.slice(0, 4) ? d.slice(5) : d)} ${weekOf(d)}`
  const change = d => { setSel(d); setEdit(null) }
  return <section><div className="wrap"><h2>存摺</h2>
    {parent && <p>加時間：傳批改照片，或直接跟 Claude 說</p>}
    {!day ? <p>還沒有紀錄。第一張考卷登記後會出現在這裡。</p> : <>
      <Tabs name="day" label="日期" tabs={days.map(d => ({ key: d, label: short(d) }))} value={day} onChange={change} panel={() => 'day-panel'} />
      <div role="tabpanel" id="day-panel" aria-labelledby={'day-tab-' + day}>
        <h3>{+day.slice(0, 4)} 年 {+day.slice(5, 7)} 月 {+day.slice(8)} 日（星期{weekOf(day)}）</h3>
        <ul className="log">{rows.filter(x => x.t === day).map(x => {
          const id = x.k + x.id
          if (edit === id) return <li key={id} className="open"><ReviewRow p={x} call={call} busy={busy} done={() => setEdit(null)} /></li>
          return <li key={id}>
            {x.k === 's' ? <p>{nm(s.subjects, x.subject)} {x.points} 分<small>{nm(s.kinds, x.kind)}・{x.title}{x.minutes ? '' : x.kind !== 'school' && x.points >= pass(x.kind) ? '・當天已存滿' : '・這次沒達標'}{s.rewards.filter(r => r.code in x.rewards).map(r => `・${r.name} +${x.rewards[r.code]}`)}{x.frozen > 0 && <mark>待訂正，訂正完 +{x.frozen}</mark>}{x.uncollected > 0 && <mark className="new">等待收取 +{x.uncollected}</mark>}</small></p>
              : x.k === 'b' ? <p>{x.note}<small>特別加的時間</small></p>
              : <p>打電動<small>{x.state === 'run' ? '計時中' : x.state === 'wait' ? '等家長審核' : x.approved_minutes !== x.used ? `計時 ${x.used} 分，家長改為 ${x.approved_minutes} 分` : '家長已核准'}</small></p>}
            {x.state !== 'run' && <b className={x.k === 'b' ? 's' : x.k}>{x.k === 's' ? '+' + total(x) : x.k === 'b' ? '+' + x.minutes : (x.approved_minutes ?? x.used) ? '−' + (x.approved_minutes ?? x.used) : 0} 分</b>}
            {parent && x.k === 'p' && x.state !== 'run' && <div className="acts"><button className="link" onClick={() => { setSel(day); setEdit(id) }}>修改</button></div>}
            {x.photos?.length > 0 && <Photos list={x.photos} />}</li>
        })}</ul></div></>}</div></section>
}

function Photos({ list }) {
  return <div className="photos">{[['graded', '批改'], ['fixed', '訂正']].flatMap(([stage, name]) =>
    list.filter(p => p.stage === stage).map((p, i, mine) => {
      const label = mine.length > 1 ? `${name} ${i + 1}` : name
      return <figure key={p.id} className={p.h >= p.w ? undefined : 'wide'}><figcaption>{label}</figcaption>
        <a href={'/api/photos/' + p.id} target="_blank" rel="noreferrer"><img src={'/api/photos/' + p.id} width={p.w || 4} height={p.h || 3} loading="lazy" alt={`${label}照片，點開看原圖`} /></a></figure>
    }))}</div>
}

function Rules({ s, call, busy }) {
  const [f, setF] = useState(null)
  const init = () => ({ tiers: s.kinds.flatMap(k => k.tiers.map(t => ({ ...t, kind: k.code }))), home_per_day: s.setting.home_per_day, rewards: Object.fromEntries(s.rewards.map(x => [x.code, x.minutes])), weights: Object.fromEntries(s.subjects.map(x => [x.code, x.weight])) })
  const num = o => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, Number(v)]))
  const go = async e => { e.preventDefault(); if (await call('PUT', 'rules', { tiers: f.tiers.map(t => ({ kind: t.kind, min_points: Number(t.min_points), minutes: Number(t.minutes) })), home_per_day: Number(f.home_per_day), rewards: num(f.rewards), weights: num(f.weights) }, '約定已更新。')) setF(null) }
  const tier = (i, k, v) => setF({ ...f, tiers: f.tiers.map((t, j) => j === i ? { ...t, [k]: v } : t) })
  const field = (g, x, tail, min, max) => <label key={x.code}>{x.name}{tail}<input id={g + x.code} type="number" min={min} max={max} value={f[g][x.code]} onChange={e => setF({ ...f, [g]: { ...f[g], [x.code]: e.target.value } })} required /></label>
  return <section className="review"><div className="wrap"><h2>約定</h2>{!f ? <button className="btn" onClick={() => setF(init())}>修改約定</button> : <form className="card grid" onSubmit={go}>
    {s.kinds.map(k => <fieldset key={k.code}><legend>{k.name}{k.code === 'word' && '・只有數學'}</legend>{k.code === 'word' && <p>應用題要另外改</p>}{f.tiers.map((t, i) => t.kind === k.code && <div className="tier" key={i}>
      <label>幾分以上<input id={`t${i}p`} type="number" min="1" max="100" value={t.min_points} onChange={e => tier(i, 'min_points', e.target.value)} required /></label>
      <label>幾分鐘{k.weighted ? '×權重' : k.code === 'word' ? '' : '（每科一樣）'}<input id={`t${i}m`} type="number" min="1" max="120" value={t.minutes} onChange={e => tier(i, 'minutes', e.target.value)} required /></label>
      <button type="button" className="link" disabled={f.tiers.filter(x => x.kind === k.code).length < 2} onClick={() => setF({ ...f, tiers: f.tiers.filter((_, j) => j !== i) })}>刪除</button></div>)}
      <button type="button" className="link" onClick={() => setF({ ...f, tiers: [...f.tiers, { kind: k.code, min_points: '', minutes: '' }] })}>加一級</button></fieldset>)}
    {s.subjects.map(k => field('weights', k, '權重', 0, 50))}
    {s.rewards.map(k => field('rewards', k, '幾分鐘×權重', 0, 60))}
    <label>練習卷一天最多存幾張（0 是不限）<input id="home_per_day" type="number" min="0" max="20" value={f.home_per_day} onChange={e => setF({ ...f, home_per_day: e.target.value })} required /></label>
    <p className="wide">只影響之後登記的考卷，已經存進去的不會變。沒達標、還沒訂正的考卷，訂正獎勵按訂正當時的約定算。</p>
    <div className="wide acts"><button className="btn go" disabled={busy}>儲存</button><button type="button" className="btn" onClick={() => setF(null)}>取消</button></div></form>}</div></section>
}

createRoot(document.getElementById('root')).render(<App />)

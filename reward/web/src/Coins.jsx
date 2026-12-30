// 收取新時間：按鈕、數字一下一下跳、金幣和聲音。金幣和聲音都是自己畫、自己合成的。
import { useEffect, useRef, useState } from 'react'

let audio
// 一定要在點按當下（不能等網路回來）呼叫，手機才肯出聲
function unlock() {
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext
    audio ||= new Ctx()
    const ready = audio.resume()
    ready.catch(() => {})
    const mute = audio.createBufferSource()
    mute.buffer = audio.createBuffer(1, 1, audio.sampleRate)
    mute.connect(audio.destination)
    mute.start(0)
    return ready
  } catch { return null }     // 沒有聲音也照樣收取
}

// 一個音：from 滑到 to
function tone(from, to, length, loud) {
  try {
    if (audio?.state !== 'running') return
    const at = audio.currentTime, osc = audio.createOscillator(), vol = audio.createGain()
    osc.frequency.setValueAtTime(from, at)
    osc.frequency.exponentialRampToValueAtTime(to, at + length)
    vol.gain.setValueAtTime(loud, at)
    vol.gain.exponentialRampToValueAtTime(.0001, at + length)
    osc.connect(vol).connect(audio.destination)
    osc.start(at)
    osc.stop(at + length)
  } catch { /* 出不了聲就算了 */ }
}
const pop = () => tone(320, 900, .09, .16)                                  // 啵
const ding = () => [1, 2.76, 5.4].forEach((r, k) => tone(1320 * r, 1320 * r, .7, .1 / (k + 1)))   // 噹

const still = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

// show／setShow：收取過程中大數字要顯示的值（null 表示直接顯示最新的存款）
export default function Coins({ s, call, busy, running, active, setShow, big }) {
  const [win, setWin] = useState(null)     // 收完的結果：{ got, note }
  const [rain, setRain] = useState(0)      // 天上掉金幣：這次收到幾分鐘
  const [fly, setFly] = useState(null)     // 飛向大數字的金幣：{ style, n }
  const timer = useRef(0)
  const pending = useRef(null)             // 跳到一半的收取結果
  const sending = useRef(null)             // 按下後、開跳前：大數字停在這個舊值
  const turn = useRef(0)                   // 第幾次按收取
  const here = useRef(false)
  here.current = active && !running
  const settle = () => { clearInterval(timer.current); setShow(sending.current); pending.current?.(); pending.current = null }
  const halt = () => { settle(); clearTimeout(timer.current); setFly(null) }
  useEffect(() => () => { clearInterval(timer.current); here.current = false }, [])
  useEffect(() => { if (!active || running) { halt(); setRain(0) } }, [active, running])
  // 切到別的分頁時不倒數，回來還看得到
  useEffect(() => { if (!win || !active) return; const t = setTimeout(() => setWin(null), 6000); return () => clearTimeout(t) }, [win, active])
  useEffect(() => { if (!rain) return; const t = setTimeout(() => setRain(0), 2600); return () => clearTimeout(t) }, [rain])
  const parent = s.role === 'parent', n = s.coins
  const ready = !parent && !running && n > 0

  const take = async e => {
    const mine = ++turn.current
    const sound = unlock()
    const from = s.balance, owed = s.debt
    const button = e.currentTarget.getBoundingClientRect()
    halt(); setWin(null); setRain(0); sending.current = from; setShow(from)     // 要在送出前：回應一到畫面就換新數字
    const d = await call('POST', 'coins', {})
    if (!d) { sending.current = null; return setShow(null) }
    await Promise.race([sound, new Promise(done => setTimeout(done, 300))]).catch(() => {})
    if (mine !== turn.current) return     // 等聲音解鎖時又按了一次，舊的不演了
    sending.current = null
    const quiet = still(), rest = owed - d.got
    const done = () => setWin({
      got: d.got,
      note: !d.got || !owed ? '' : rest < 0 ? `先補上之前多用的 ${owed} 分鐘` : `+${d.got} 先補上之前多用的${rest ? `，還差 ${rest} 分鐘` : ''}`,
    })
    if (!here.current) { setShow(null); if (d.got) done(); return }
    const delta = d.balance - from, steps = Math.min(20, Math.max(0, delta))
    if (!quiet && steps) setRain(d.got)     // 和跳數字同時開始；全拿去補欠款就不下，免得蓋住說明
    big.current?.focus({ preventScroll: true })
    if (!d.got || !steps) { setShow(null); done(); if (d.got) ding(); return }
    if (quiet) setShow(null)
    const to = big.current.querySelector('b').getBoundingClientRect()
    const x = button.x + button.width / 2, y = button.y + button.height / 2
    const style = { '--x': `${x}px`, '--y': `${y}px`, '--dx': `${to.x + to.width / 2 - x}px`, '--dy': `${to.y + to.height / 2 - y}px` }
    let i = 0
    pending.current = done
    timer.current = setInterval(() => {
      if (i === steps) { settle(); ding(); timer.current = setTimeout(() => setFly(null), 400); return }   // 讓最後幾枚飛完
      i++
      pop()
      if (quiet) return
      setShow(from + Math.round(delta * i / steps))
      setFly({ style, n: i })
    }, 110)
  }

  return <div className="coins">
    <div role="status">{n > 0 && parent ? <span className="tag">孩子還有 +{n} 等待收取</span>
      : n > 0 && running ? <span className="tag">新存進 +{n}，玩完再收</span>
      : ready ? <span className="sr">你有新時間 +{n}</span>
      : win && (!win.got ? <span className="tag">這些金幣已經收過了</span>
        : <>{win.note && <span className="tag">{win.note}</span>}<span className={win.note || !still() ? 'sr' : 'tag'}>收到 +{win.got}{running ? '' : `，現在有 ${s.balance} 分鐘`}</span></>)}</div>
    {ready && <><button type="button" className="btn take" disabled={busy} onClick={take}>你有新時間 +{n}，按我收取</button>
      <p>{s.debt > 0 ? '收了會先補上之前多用的' : '等待你收取，收了才能玩'}</p></>}
    {rain > 0 && <Rain got={rain} />}
    {fly && Array.from({ length: fly.n }, (_, i) => <i key={i} className="fly" style={fly.style} aria-hidden="true" />)}
  </div>
}

function Rain({ got }) {
  const many = Math.min(24, Math.max(8, got))
  return <div className="rain" aria-hidden="true">
    {Array.from({ length: many }, (_, i) => <i key={i} style={{ '--x': `${(i * 37) % 92 + 2}%`, '--y': `${(i * 53) % 55 + 8}%`, '--wait': `${(i % 6) * .1}s` }} />)}
    <b>+{got}</b></div>
}

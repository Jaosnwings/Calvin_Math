// 時間入帳的慶祝：按鈕、掉金幣、叮噹聲。金幣和聲音都是自己畫、自己合成的。
import { useEffect, useState } from 'react'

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
  } catch { return null }     // 沒有聲音也照樣掉金幣
}

async function chime(ready) {
  try {
    await Promise.race([ready, new Promise(done => setTimeout(done, 300))])
    if (audio?.state !== 'running') return
    ;[1420, 1690, 1530, 1810, 1470, 1640].forEach((base, i) => {
      const at = audio.currentTime + i * .17
      ;[1, 2.76, 5.4].forEach((ratio, k) => {      // 不成整數倍的泛音才有金屬聲
        const tone = audio.createOscillator(), vol = audio.createGain()
        tone.frequency.value = base * ratio
        vol.gain.setValueAtTime(.07 / (k + 1), at)
        vol.gain.exponentialRampToValueAtTime(.0001, at + .4)
        tone.connect(vol).connect(audio.destination)
        tone.start(at)
        tone.stop(at + .4)
      })
    })
  } catch { /* 出不了聲就算了 */ }
}

export default function Coins({ s, call, busy, running }) {
  const [win, setWin] = useState(null)     // 剛收到的：{ got, at }
  useEffect(() => { if (!win) return; const t = setTimeout(() => setWin(null), win.got ? 2600 : 6000); return () => clearTimeout(t) }, [win])
  const parent = s.role === 'parent', n = s.coins
  const ready = !parent && !running && n > 0
  const take = async () => {
    const sound = unlock()
    const d = await call('POST', 'coins', {})
    if (!d) return
    setWin({ got: d.got, at: Date.now() })
    if (d.got) chime(sound)
  }
  return <div className="coins">
    <div role="status">{n > 0 && parent ? <span className="tag">孩子還有 +{n} 還沒收</span>
      : n > 0 && running ? <span className="tag">新存進 +{n}，玩完再收</span>
      : ready ? <span className="sr">你有新時間 +{n}</span>
      : win && (win.got ? <span className="sr">收到 +{win.got} 分鐘！</span> : <span className="tag">這些金幣已經收過了</span>)}</div>
    {ready && <><button className="btn take" disabled={busy} onClick={take}>你有新時間 +{n}，按我收金幣</button>
      <p>{s.debt > 0 ? '已經存好了，先補上之前多用的' : '已經存好了'}</p></>}
    {win?.got > 0 && <Rain key={win.at} got={win.got} />}
  </div>
}

function Rain({ got }) {
  const many = Math.min(24, Math.max(8, got))
  return <div className="rain" aria-hidden="true">
    {Array.from({ length: many }, (_, i) => <i key={i} style={{ '--x': `${(i * 37) % 92 + 2}%`, '--y': `${(i * 53) % 55 + 8}%`, '--wait': `${(i % 6) * .1}s` }} />)}
    <b>+{got}</b></div>
}

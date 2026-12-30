// 圖解遊戲規則：字少、一張圖一件事。數字都讀目前的約定。列印網頁時只印這一段。
const ink = '#1d2145'
const Svg = p => <svg viewBox="0 0 100 84" aria-hidden="true" stroke={ink} strokeWidth="4" strokeLinejoin="round" strokeLinecap="round">{p.children}</svg>
const Paper = ({ n, c }) => <><rect x="24" y="6" width="52" height="72" rx="4" fill="#fff" /><path d="M34 52h32M34 64h22" /><text x="50" y="40" textAnchor="middle" fontSize="28" fill={c} stroke="none">{n}</text></>
const pics = {
  school: n => <Svg><Paper n={n} c="#d42f2f" /></Svg>,
  fix: () => <Svg><rect x="12" y="6" width="54" height="72" rx="4" fill="#fff" /><path d="m22 20 10 10m0-10L22 30" stroke="#d42f2f" /><path d="M42 25h14" /><path d="m21 54 7 8 13-17" stroke="#1f9a3d" strokeWidth="6" /><path d="m54 62 4-15 28-30 11 10-28 30z" fill="#ffcf33" /></Svg>,
  bank: () => <Svg>{[[8, 56, '#ff7a2f'], [8, 32, '#ff7a2f'], [54, 56, '#ffcf33'], [54, 32, '#ffcf33'], [31, 8, '#22b8a6']].map(([x, y, c]) => <rect key={x + '-' + y} x={x} y={y} width="40" height="22" rx="3" fill={c} />)}</Svg>,
  start: () => <Svg><rect x="8" y="12" width="84" height="60" rx="12" fill="#4fd66a" /><path d="M40 27v30l25-15z" fill="#fff" /></Svg>,
  stop: () => <Svg><rect x="8" y="12" width="84" height="60" rx="12" fill="#ff8f8f" /><rect x="37" y="29" width="26" height="26" rx="2" fill="#fff" /></Svg>,
  check: () => <Svg><rect x="8" y="8" width="84" height="68" rx="8" fill="#fff" /><path d="m28 42 15 17 30-34" fill="none" stroke="#1f9a3d" strokeWidth="11" /></Svg>,
}

const Step = ({ pic, title, sub }) => <li><div className="quest">{pic}<h3>{title}</h3><p>{sub}</p></div></li>

export default function Guide({ s }) {
  const [school, home, word] = ['school', 'home', 'word'].map(c => s.kinds.find(k => k.code === c))
  const [turnin, fix] = ['turnin', 'fix'].map(c => s.rewards.find(r => r.code === c))
  const cap = s.setting.home_per_day
  const levels = [...school.tiers].reverse()
  const cols = [
    ...levels.map((t, i) => ({ k: t.min_points, top: t.min_points + ' 分', sub: '以上', m: t.minutes, c: 'l' + Math.min(i, 2) })),
    { k: 'fix', top: `沒到 ${school.pass_score}`, sub: '訂正完', m: fix.minutes, c: 'fix' },
    { k: 'turnin', top: '主動交', sub: '考卷', m: turnin.minutes, c: 'turnin' }]
  // 家裡兩種卷的分數線合在一起當欄位；每格是該分數拿得到的最高級（tiers 由高到低）
  const marks = [...new Set([...home.tiers, ...word.tiers].map(t => t.min_points))].sort((a, b) => a - b)
  const rows = [{ k: home.code, name: '每一科', tiers: home.tiers }, { k: word.code, name: <>數學<small>應用題</small></>, tiers: word.tiers }]
  return <section className="guide"><div className="wrap">
    <h1 className="print-title">電動時間銀行：遊戲規則</h1>
    <h2>時間價目表</h2>
    <div className="board"><p className="roof">學校考卷</p>
      <table><thead><tr><th scope="col"><span className="sr">科目</span></th>{cols.map(c => <th scope="col" key={c.k} className={c.c}>{c.top}<small>{c.sub}</small></th>)}</tr></thead>
        <tbody>{s.subjects.map(x => <tr key={x.code}><th scope="row">{x.name}</th>{cols.map(c => <td key={c.k} className={c.c}>+{x.weight * c.m}</td>)}</tr>)}</tbody></table>
      <p className="unit">數字是分鐘。「主動交考卷」可以再加上去。</p></div>
    <div className="board"><p className="roof">家裡練習卷</p>
      <table><thead><tr><th scope="col"><span className="sr">科目</span></th>{marks.map((p, i) => <th scope="col" key={p} className={'l' + Math.min(i, 2)}>{p} 分<small>{p === 100 ? '全對' : '以上'}</small></th>)}</tr></thead>
        <tbody>{rows.map(r => <tr key={r.k}><th scope="row">{r.name}</th>{marks.map((p, i) => { const t = r.tiers.find(t => p >= t.min_points); return <td key={p} className={'l' + Math.min(i, 2)}>{t ? '+' + t.minutes : '－'}</td> })}</tr>)}</tbody></table>
      <p className="unit">主動寫完、訂正完，才存進來</p></div>
    <h2>時間怎麼進來？</h2>
    <ol className="steps"><Step pic={pics.school(school.pass_score)} title="寫考卷" sub="看第一次分數" /><Step pic={pics.fix()} title="訂正完" sub="滿分不用訂正" /><Step pic={pics.bank()} title="存進來" sub="沒用完會留著" /></ol>
    <h2>時間怎麼用？</h2>
    <ol className="steps"><Step pic={pics.start()} title="按開始" sub="才可以玩" /><Step pic={pics.stop()} title="按結束" sub="玩完馬上按" /><Step pic={pics.check()} title="爸媽確認" sub="看時間對不對" /></ol>
    <h2>記住這幾件事</h2>
    <ul className="keep">
      <li>考不好，不會扣時間。</li><li>假日才可以玩。</li><li>同一張考卷只能存一次。</li><li>自己寫，不看答案。</li><li>忘了按開始，要告訴爸媽。</li>
      {cap > 0 && <li>練習卷一天最多存 {cap} 張。</li>}
    </ul>
    <div className="acts pdf">{s.pdf_ok
      ? <><a className="btn" href="/price-list.pdf" target="_blank" rel="noopener">打開價目表</a><a className="btn" href="/price-list.pdf" download>下載</a></>
      : <><p>約定改過了，請按列印，另存成 PDF</p><button type="button" className="btn" onClick={() => window.print()}>列印</button></>}</div>
    </div></section>
}

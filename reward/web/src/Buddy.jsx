import { useState } from 'react'

// 自己設計的積木小人：方頭、耳機、連帽衣。不使用任何遊戲的角色或素材。
// face 是頭像版本：照片載入完成才換掉畫的頭，載入中或載不到都是畫的頭。
export default function Buddy({ mood, face }) {
  const [bad, setBad] = useState(null)     // 載入失敗的版本；換新版本會再試
  const [loaded, setLoaded] = useState(null)     // 已經載入完成的版本
  const src = face && bad !== face
  const photo = src && loaded === face
  const play = mood === 'play', zero = mood === 'zero'
  return <svg className={'buddy ' + mood} viewBox="0 0 150 200" role="img" aria-label={play ? '積木小人正在打電動' : zero ? '積木小人在等新的積木' : '積木小人在揮手'}>
    <rect x="42" y="148" width="30" height="50" rx="3" fill="#3b3f8f" /><rect x="78" y="148" width="30" height="50" rx="3" fill="#2f3278" />
    <rect x="40" y="186" width="33" height="14" rx="3" fill="#fff" /><rect x="77" y="186" width="33" height="14" rx="3" fill="#dfe6f5" />
    <rect x="36" y="86" width="78" height="66" rx="5" fill="#7a5cff" /><path d="M96 86h13a5 5 0 0 1 5 5v56a5 5 0 0 1-5 5H96z" fill="#6246e0" />
    <path d="M58 86h34l-6 13H64z" fill="#5638cf" /><rect x="54" y="122" width="42" height="20" rx="4" fill="#6246e0" />
    {play ? <g className="hands"><rect x="18" y="92" width="22" height="42" rx="5" fill="#8d72ff" /><rect x="110" y="92" width="22" height="42" rx="5" fill="#6246e0" />
      <rect x="22" y="120" width="34" height="18" rx="5" fill="#8d72ff" /><rect x="94" y="120" width="34" height="18" rx="5" fill="#6246e0" />
      <rect x="46" y="112" width="58" height="30" rx="10" fill="#1d2145" /><path d="M58 122h5v-5h5v5h5v5h-5v5h-5v-5h-5z" fill="#fff" /><circle cx="88" cy="131" r="4" fill="#ffcf33" /><circle cx="96" cy="122" r="4" fill="#ff5f8f" /></g>
      : <><rect x="14" y="90" width="22" height="58" rx="5" fill="#8d72ff" /><rect x="14" y="136" width="22" height="14" rx="4" fill="#f2b48a" />
        {zero ? <><rect x="114" y="90" width="22" height="58" rx="5" fill="#6246e0" /><rect x="114" y="136" width="22" height="14" rx="4" fill="#e39f73" /></>
          : <>{photo && <rect x="108" y="88" width="14" height="11" rx="3" fill="#6246e0" />}{/* 手往外張（免得被照片的頭蓋住）後露出的縫，用肩膀補起來 */}
          <g transform={photo ? 'rotate(12 125 100)' : undefined}>
            <g className="wave"><rect x="114" y="46" width="22" height="58" rx="5" fill="#6246e0" /><rect x="114" y="36" width="22" height="16" rx="4" fill="#e39f73" /></g></g></>}</>}
    {src && <g className="face"><image key={face} href={'/api/face?v=' + face} x="34" y="-8" width="82" height="100" preserveAspectRatio="xMidYMax meet"
      opacity={photo ? 1 : 0} onLoad={() => setLoaded(face)} onError={() => setBad(face)} /></g>}
    {!photo && <g className="head"><rect x="42" y="26" width="66" height="60" rx="8" fill="#f2b48a" /><path d="M94 26h6a8 8 0 0 1 8 8v44a8 8 0 0 1-8 8h-6z" fill="#e39f73" />
      <path d="M38 44V28a10 10 0 0 1 10-10h54a10 10 0 0 1 10 10v16H98V34H84v8H70v-8H56v10z" fill="#4a2c20" />
      <path d="M34 52V30a18 18 0 0 1 18-18h46a18 18 0 0 1 18 18v22" fill="none" stroke="#1d2145" strokeWidth="6" />
      <rect x="28" y="46" width="15" height="26" rx="5" fill="#22b8a6" /><rect x="107" y="46" width="15" height="26" rx="5" fill="#189485" />
      {zero ? <><rect x="56" y="57" width="12" height="4" fill="#1d2145" /><rect x="82" y="57" width="12" height="4" fill="#1d2145" /><rect x="68" y="72" width="14" height="4" rx="2" fill="#1d2145" /></>
        : <><rect x="58" y="50" width="8" height="12" rx="2" fill="#1d2145" /><rect x="84" y="50" width="8" height="12" rx="2" fill="#1d2145" /><path d="M62 69h26v2a9 9 0 0 1-9 9h-8a9 9 0 0 1-9-9z" fill="#8c2f2a" /></>}
    </g>}</svg>
}

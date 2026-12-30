// 主分頁和日期分頁共用：左右鍵、Home、End 切換，只有選中的那個可以用 Tab 鍵移到。
export default function Tabs({ name, label, tabs, value, onChange, panel }) {
  const move = e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return   // Alt+← 等留給瀏覽器
    const at = tabs.findIndex(t => t.key === value), last = tabs.length - 1
    const to = { ArrowLeft: at ? at - 1 : last, ArrowRight: at < last ? at + 1 : 0, Home: 0, End: last }[e.key]
    if (to === undefined) return
    e.preventDefault()
    onChange(tabs[to].key)
    e.currentTarget.children[to].focus()
  }
  return <div className={'tabs ' + name} role="tablist" aria-label={label} onKeyDown={move}>
    {tabs.map(t => <button type="button" role="tab" key={t.key} id={`${name}-tab-${t.key}`} aria-selected={t.key === value}
      aria-controls={panel(t.key)} tabIndex={t.key === value ? 0 : -1} onClick={() => onChange(t.key)}>
      <span>{t.label}</span>{t.badge && <em>{t.badge}</em>}</button>)}
  </div>
}

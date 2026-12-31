export default function FpsBadge({ visible, fps, quality }) {
  if (!visible) return null
  return <div className="fps-badge">{fps || '--'} fps · {quality}</div>
}

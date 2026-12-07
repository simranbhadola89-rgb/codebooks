// Highlighter-stroke bars. score === null means not enough data yet.
export default function TopicMarks({ scores, minSubmissions = 3 }) {
  if (!scores.length) return <p className="sub">No data yet. Submit a solution to start building your topic profile.</p>;
  return (
    <div className="marks" role="list">
      {[...scores].sort((a, b) => (a.accuracy ?? 101) - (b.accuracy ?? 101)).map((t) => (
        <div className="mark" role="listitem" key={t.topic}>
          <span>{t.topic}</span>
          <div>{t.accuracy !== null && <div className={`stroke ${t.accuracy < 50 ? "weak" : t.accuracy >= 75 ? "good" : ""}`} style={{ width: `${t.accuracy}%` }} />}</div>
          <span className="num">{t.accuracy !== null ? `${t.accuracy}%` : "n/a"}</span>
        </div>
      ))}
      {scores.some((t) => t.accuracy === null) && <p className="sub">n/a: fewer than {minSubmissions} submissions in that topic.</p>}
    </div>
  );
}

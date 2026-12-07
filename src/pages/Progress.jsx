import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api.js";

const dayKey = (d) => d.toISOString().slice(0, 10);

function Heatmap({ rows }) {
  const map = Object.fromEntries(rows.map((r) => [r.day, r.submissions]));
  const days = useMemo(() => Array.from({ length: 140 }, (_, i) => { const d = new Date(); d.setDate(d.getDate() - 139 + i); return dayKey(d); }), []);
  const level = (n) => (!n ? 0 : n < 2 ? 1 : n < 4 ? 2 : 3);
  return (
    <div>
      <div className="heat" role="img" aria-label="Submission activity over the last 20 weeks">
        {days.map((k) => <span key={k} className={`cell l${level(map[k])}`} title={`${k}: ${map[k] || 0} submissions`} />)}
      </div>
      {!rows.length && <p className="sub">No activity yet. Each day you submit code will appear here.</p>}
    </div>
  );
}

export default function Progress() {
  const [s, setS] = useState(null), [solved, setSolved] = useState([]), [subs, setSubs] = useState([]), [act, setAct] = useState([]), [an, setAn] = useState(null);
  const [lvl, setLvl] = useState("All"), [topic, setTopic] = useState("All"), [err, setErr] = useState("");
  useEffect(() => {
    Promise.all([api.getProgress(), api.getSolved(), api.getSubmissions(), api.getActivity(), api.getAnalytics()])
      .then(([a, b, c, d, e]) => { setS(a); setSolved(b); setSubs(c); setAct(d); setAn(e); }).catch((e) => setErr(e.message));
  }, []);
  if (err) return <p className="err" role="alert">{err}</p>;
  if (!s) return <p>Loading your progress</p>;
  const topics = ["All", ...new Set(solved.map((x) => x.topic))];
  const list = solved.filter((x) => (lvl === "All" || x.difficulty === lvl) && (topic === "All" || x.topic === topic));
  const bar = (n, t) => <div className="track"><div className="fill" style={{ width: t ? `${(100 * n) / t}%` : 0 }} /></div>;

  return (
    <>
      <h1>Progress</h1>
      <p className="sub">A question counts as solved only after a submission is Accepted on every test.</p>
      <div className="grid g3">
        <div className="card stat"><b>{s.solved} / {s.total_problems}</b><span>Solved ({s.completion_pct}% complete)</span>{bar(s.solved, s.total_problems)}</div>
        {["Easy", "Medium", "Hard"].map((k) => (
          <div className="card stat" key={k}><b>{s.by_difficulty[k]} / {s.totals[k]}</b><span>{k}</span>{bar(s.by_difficulty[k], s.totals[k])}</div>
        ))}
      </div>
      <section className="card mt"><h2>Activity</h2><Heatmap rows={act} />
        <p className="sub">Current streak {s.streak} days, longest {s.longest_streak}. A day counts when you get at least one Accepted submission.</p></section>
      <section className="card mt"><h2>Solved by topic</h2>
        {an.topics.length ? <ul className="list">{an.topics.map((t) => <li className="row" key={t.topic}><span>{t.topic}</span><span>{solved.filter((x) => x.topic === t.topic).length} solved, {t.submissions} submissions</span></li>)}</ul>
          : <p className="sub">No topic data yet.</p>}</section>
      <section className="card mt"><h2>Solved questions</h2>
        <div className="chips">{["All", "Easy", "Medium", "Hard"].map((t) => <button key={t} className={`chip ${t === lvl ? "on" : ""}`} aria-pressed={t === lvl} onClick={() => setLvl(t)}>{t}</button>)}</div>
        {topics.length > 1 && <div className="chips">{topics.map((t) => <button key={t} className={`chip ${t === topic ? "on" : ""}`} aria-pressed={t === topic} onClick={() => setTopic(t)}>{t}</button>)}</div>}
        {!solved.length ? <p className="sub">You have not solved anything yet. <Link to="/practice">Pick a problem</Link>.</p> : (
          <div className="scroll"><table><thead><tr><th>Question</th><th>ID</th><th>Difficulty</th><th>Topic</th><th>Solved on</th><th>Status</th></tr></thead>
            <tbody>{list.map((x) => <tr key={x.id}><td><Link to={`/practice/${x.id}`}>{x.title}</Link></td><td>{x.id}</td><td className={`tag ${x.difficulty}`}>{x.difficulty}</td><td>{x.topic}</td><td>{new Date(x.solved_at).toLocaleDateString()}</td><td className="done">{x.status}</td></tr>)}
              {!list.length && <tr><td colSpan="6">No solved questions match these filters.</td></tr>}</tbody></table></div>)}
      </section>
      <section className="card mt"><h2>Submission history</h2>
        {!subs.length ? <p className="sub">No submissions yet.</p> : (
          <div className="scroll"><table><thead><tr><th>Question</th><th>Submitted</th><th>Language</th><th>Verdict</th><th>Runtime</th><th>Memory</th></tr></thead>
            <tbody>{subs.map((x) => <tr key={x.id}>
              <td><Link to={`/submissions/${x.id}`}>{x.title}</Link></td>
              <td>{new Date(x.created_at).toLocaleString()}</td><td>{x.language}</td>
              <td className={x.verdict === "Accepted" ? "done" : "err"}>{x.verdict}</td>
              <td>{x.runtime_ms != null ? `${x.runtime_ms} ms` : "n/a"}</td>
              <td>{x.memory_kb ? `${(x.memory_kb / 1024).toFixed(1)} MB` : "n/a"}</td></tr>)}</tbody></table></div>)}
      </section>
    </>
  );
}

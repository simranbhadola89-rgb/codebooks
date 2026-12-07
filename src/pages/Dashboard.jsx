import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api.js";

export default function Dashboard() {
  const [me, setMe] = useState(null);
  const [subs, setSubs] = useState([]);
  const [probs, setProbs] = useState([]);
  const [err, setErr] = useState("");
  useEffect(() => {
    Promise.all([api.getMe(), api.getSubmissions(), api.getProblems()]).then(([m, s, p]) => { setMe(m); setSubs(s.slice(0, 5)); setProbs(p); }).catch((e) => setErr(e.message));
  }, []);
  if (err) return <p className="err" role="alert">{err}</p>;
  if (!me) return <p>Loading your dashboard</p>;
  const next = probs.find((p) => !p.solved);

  return (
    <>
      <h1>Welcome, {me.name}</h1>
      <p className="sub">{me.streak ? `You are on a ${me.streak}-day streak. Solve one problem today to keep it.` : "Solve a problem to start your streak."}</p>
      <div className="grid g3">
        <div className="card stat"><b>{me.solved}</b><span>Solved of {me.total_problems}</span></div>
        <div className="card stat"><b>{me.streak} days</b><span>Current streak (best {me.longest_streak})</span></div>
        <div className="card stat"><b>{me.xp}</b><span>XP, level {me.level}</span></div>
      </div>
      <div className="grid g2 mt">
        <section className="card">
          <h2>Next problem</h2>
          {next ? <div className="row"><div>{next.title}<small>{next.topic} · {next.difficulty}</small></div><Link className="btn" to={`/practice/${next.id}`}>Start</Link></div>
                : <p className="sub">You have solved every available problem.</p>}
        </section>
        <section className="card">
          <h2>Recent activity</h2>
          {subs.length === 0 ? <p className="sub">No activity yet. <Link to="/practice">Open a problem</Link> and submit your first solution.</p> : (
            <ul className="list">{subs.map((s) => (
              <li className="row" key={s.id}><div>{s.title}<small>{new Date(s.created_at).toLocaleString()}</small></div><span className={s.verdict === "Accepted" ? "done" : "err"}>{s.verdict}</span></li>
            ))}</ul>
          )}
        </section>
      </div>
    </>
  );
}

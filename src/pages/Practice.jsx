import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api.js";

export default function Practice() {
  const [items, setItems] = useState(null);
  const [level, setLevel] = useState("All");
  const [err, setErr] = useState("");
  useEffect(() => { api.getProblems().then(setItems).catch((e) => setErr(e.message)); }, []);
  if (err) return <p className="err" role="alert">{err}</p>;
  if (!items) return <p>Loading problems</p>;
  const shown = items.filter((p) => level === "All" || p.difficulty === level);

  return (
    <>
      <h1>Practice</h1>
      <p className="sub">Write the solution function. The platform runs it against the tests for you.</p>
      <div className="chips">
        {["All", "Easy", "Medium", "Hard"].map((t) => <button key={t} className={`chip ${t === level ? "on" : ""}`} aria-pressed={t === level} onClick={() => setLevel(t)}>{t}</button>)}
      </div>
      <div className="card"><ul className="list">
        {shown.map((p) => (
          <li className="row" key={p.id}>
            <div><Link to={`/practice/${p.id}`}>{p.title}</Link><small>{p.topic}</small></div>
            <div><span className={`tag ${p.difficulty}`}>{p.difficulty}</span> {p.solved ? <span className="done">Solved</span> : null}</div>
          </li>
        ))}
        {!shown.length && <li className="row">No {level.toLowerCase()} problems yet.</li>}
      </ul></div>
    </>
  );
}

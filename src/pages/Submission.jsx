import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api } from "../services/api.js";

const NAMES = { python: "Python", cpp: "C++", java: "Java" };

export default function Submission() {
  const { sid } = useParams();
  const [sub, setSub] = useState(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    setSub(null); setErr("");
    api.getSubmission(sid).then(setSub).catch((e) => setErr(e.message));
  }, [sid]);

  if (err) return <p className="err" role="alert">{err}</p>;
  if (!sub) return <p>Loading submission…</p>;

  const code = sub.code != null && sub.code !== "" ? sub.code : null;

  return (
    <>
      <p><Link to="/progress">Back to progress</Link></p>
      <h1>{sub.title}</h1>
      <p className="sub">
        {sub.difficulty && <span className={`tag ${sub.difficulty}`}>{sub.difficulty}</span>}{" "}
        {sub.topic} · Submission #{sub.id}
      </p>
      <div className="card">
        <div className="toolbar" style={{ flexWrap: "wrap", gap: "0.75rem" }}>
          <span className={sub.verdict === "Accepted" ? "done" : "err"}><b>{sub.verdict}</b></span>
          <span>{NAMES[sub.language] || sub.language}</span>
          <span>{new Date(sub.created_at).toLocaleString()}</span>
          {sub.runtime_ms != null && <span>{sub.runtime_ms} ms</span>}
          {sub.memory_kb != null && <span>{(sub.memory_kb / 1024).toFixed(1)} MB</span>}
          {sub.passed != null && <span>{sub.passed}/{sub.total} tests</span>}
        </div>
        <h2 className="mt">Submitted code</h2>
        {code ? (
          <textarea className="code" readOnly aria-label="Submitted code" spellCheck={false} value={code} />
        ) : (
          <p className="sub">Historical source code is not available for this submission.</p>
        )}
        <p className="mt">
          <Link to={`/practice/${sub.problem_id}`}>Retry this question</Link>
          {" · "}
          <Link to="/progress">Back to history</Link>
        </p>
      </div>
    </>
  );
}

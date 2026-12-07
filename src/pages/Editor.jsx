import { useEffect, useRef, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api } from "../services/api.js";
import Results from "../components/Results.jsx";

const NAMES = { python: "Python", cpp: "C++", java: "Java" };

export default function Editor() {
  const { id } = useParams();
  const [problem, setProblem] = useState(null);
  const [lang, setLang] = useState("python");
  const [codes, setCodes] = useState({});      // per-language code, preserved across failures
  const [hints, setHints] = useState([]);
  const [shown, setShown] = useState(0);
  const [res, setRes] = useState(null);
  const [busy, setBusy] = useState(null);      // "run" | "submit" | null
  const [fail, setFail] = useState("");
  const [cx, setCx] = useState({ time: "", space: "" });
  const lock = useRef(false);

  useEffect(() => {
    setProblem(null); setRes(null); setShown(0); setHints([]);
    api.getProblem(id).then((p) => { setProblem(p); setCodes(p.starter); setLang(p.languages[0]); }).catch((e) => setFail(e.message));
  }, [id]);

  const revealHint = async () => {
    const list = hints.length ? hints : (await api.getHints(id)).hints;
    setHints(list); setShown((n) => Math.min(n + 1, list.length));
  };

  const go = async (kind) => {
    if (lock.current) return;                // prevents duplicate requests
    lock.current = true; setBusy(kind); setFail(""); setRes(null);
    try {
      setRes(kind === "run" ? await api.run(id, lang, codes[lang]) : await api.submit(id, lang, codes[lang], cx.time, cx.space));
    } catch (e) {
      setFail(e.code === "infrastructure" || e.code === "network" ? `Judge unavailable: ${e.message} Your code is unchanged and this is not a problem with your solution.` : e.message);
    } finally { lock.current = false; setBusy(null); }
  };

  if (!problem) return fail ? <p className="err" role="alert">{fail}</p> : <p>Loading problem</p>;
  return (
    <>
      <p><Link to="/practice">Back to practice</Link></p>
      <h1>{problem.title} {problem.solved && <span className="done">Solved</span>}</h1>
      <p className="sub"><span className={`tag ${problem.difficulty}`}>{problem.difficulty}</span> {problem.topic}</p>
      <div className="workspace">
        <section className="card">
          <h2>Description</h2><p>{problem.description}</p>
          <h2 className="mt">Examples</h2>
          {problem.samples.map((s, i) => <div key={i}><b>Example {i + 1}</b><pre>{s.input}</pre><p className="sub">Output: {s.output}</p></div>)}
          <h2 className="mt">Constraints</h2>
          <ul>{problem.constraints.map((c) => <li key={c}>{c}</li>)}<li>Time limit {problem.time_limit_ms} ms, memory limit {problem.memory_limit_mb} MB</li></ul>
          <h2 className="mt">Hints</h2>
          {hints.slice(0, shown).map((h, i) => <p key={i} className="hint"><b>Hint {i + 1}:</b> {h}</p>)}
          {shown < problem.hint_count
            ? <button className="ghost" onClick={revealHint}>{shown ? "Show next hint" : "Show a hint"} ({shown}/{problem.hint_count})</button>
            : <p className="sub">No more hints.</p>}
        </section>
        <section>
          <div className="card">
            <div className="toolbar">
              <label htmlFor="lang" style={{ margin: 0 }}>Language</label>
              <select id="lang" value={lang} onChange={(e) => { setLang(e.target.value); setRes(null); }}>
                {problem.languages.map((l) => <option key={l} value={l}>{NAMES[l]}</option>)}
              </select>
              <button className="ghost" onClick={() => go("run")} disabled={!!busy}>{busy === "run" ? "Running…" : "Run"}</button>
              <button onClick={() => go("submit")} disabled={!!busy}>{busy === "submit" ? "Judging…" : "Submit"}</button>
            </div>
            <textarea className="code" aria-label="Code editor" spellCheck={false} value={codes[lang] ?? ""} onChange={(e) => setCodes({ ...codes, [lang]: e.target.value })}
              onKeyDown={(e) => { if (e.key === "Tab") { e.preventDefault(); const t = e.target, s = t.selectionStart; setCodes({ ...codes, [lang]: t.value.slice(0, s) + "    " + t.value.slice(t.selectionEnd) }); requestAnimationFrame(() => (t.selectionStart = t.selectionEnd = s + 4)); } }} />
            <div className="toolbar mt">
              <input aria-label="Your time complexity estimate" placeholder="Time, e.g. O(n)" value={cx.time} onChange={(e) => setCx({ ...cx, time: e.target.value })} />
              <input aria-label="Your space complexity estimate" placeholder="Space, e.g. O(1)" value={cx.space} onChange={(e) => setCx({ ...cx, space: e.target.value })} />
            </div>
            <p className="sub">Run checks the sample tests. Submit checks all tests, including hidden ones. Complexity is your own estimate and is not verified.</p>
          </div>
          {busy && <p className="card mt" role="status">{busy === "run" ? "Running your code on the sample tests…" : "Judging against all tests…"}</p>}
          {fail && <p className="card mt err" role="alert">{fail}</p>}
          {res && <Results res={res} code={codes[lang]} />}
        </section>
      </div>
    </>
  );
}

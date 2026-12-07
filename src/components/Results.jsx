import { useState } from "react";

const tone = (v) => (v === "Accepted" ? "ok" : "bad");

function Case({ c }) {
  return (
    <div className="case">
      {c.hidden ? <p className="sub">Hidden test case. Input and expected output are not shown.</p> : (
        <>
          <b>Input</b><pre>{c.input}</pre>
          <b>Expected output</b><pre>{c.expected}</pre>
        </>
      )}
      {!c.hidden && c.actual !== null && <><b>Your output</b><pre>{c.actual}</pre></>}
      {c.error && <p className="err">{c.error}</p>}
    </div>
  );
}

export function ErrorBox({ error, code }) {
  if (!error) return null;
  const src = error.line ? code.split("\n")[error.line - 1] : null;
  return (
    <div className="result bad" role="alert">
      <strong>{error.category}</strong>
      <pre>{error.message}</pre>
      {error.line && <p className="sub">Line {error.line}{error.col ? `, column ${error.col}` : ""}:</p>}
      {src !== null && src !== undefined && <pre className="srcline">{error.line} | {src}</pre>}
    </div>
  );
}

export default function Results({ res, code }) {
  const [sel, setSel] = useState(0);
  const idx = Math.min(sel, res.cases.length - 1);
  const isSubmit = res.kind === "submit";
  return (
    <section className="card mt" aria-live="polite">
      <h2 className={tone(res.verdict)}>{isSubmit ? "Submission result: " : "Run result: "}{res.verdict}</h2>
      <p>{res.passed} / {res.total} test cases passed{!isSubmit && " (sample tests only)"}</p>
      <ErrorBox error={res.error} code={code} />
      {res.verdict === "Time Limit Exceeded" && <p className="sub">Time limit: {res.time_limit_ms} ms. Look for nested loops or repeated work.</p>}
      {res.verdict === "Memory Limit Exceeded" && <p className="sub">Memory limit: {res.memory_limit_mb} MB.</p>}
      {res.cases.length > 0 && (
        <>
          <div className="chips" role="tablist" aria-label="Test cases">
            {res.cases.map((c, i) => (
              <button key={c.index} role="tab" aria-selected={i === idx} className={`chip ${i === idx ? "on" : ""} ${c.passed ? "pass" : "fail"}`} onClick={() => setSel(i)}>
                {c.passed ? "✓" : "✗"} Case {c.index}
              </button>
            ))}
          </div>
          <Case c={res.cases[idx]} />
        </>
      )}
      {isSubmit && (
        <div className="grid g3 mt">
          <div className="stat"><b>{res.runtime_ms ?? "n/a"}{res.runtime_ms != null && " ms"}</b><span>Runtime (measured)</span></div>
          <div className="stat"><b>{res.memory_kb ? (res.memory_kb / 1024).toFixed(1) + " MB" : "n/a"}</b><span>Memory (measured for Python only)</span></div>
          <div className="stat"><b>{res.complexity?.time || "not provided"}</b><span>Time complexity, self-reported</span></div>
          <div className="stat"><b>{res.complexity?.space || "not provided"}</b><span>Space complexity, self-reported</span></div>
        </div>
      )}
      {isSubmit && res.verdict === "Accepted" && (
        <p className="done mt">{res.first_solve ? `Solved! +${res.xp_earned} XP.` : "Accepted. You had already solved this one, so no extra XP."}</p>
      )}
      {isSubmit && <p className="sub">Runtime and memory percentiles are not shown because the platform does not yet store enough submissions to compare against.</p>}
    </section>
  );
}

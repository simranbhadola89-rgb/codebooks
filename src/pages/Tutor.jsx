import { useState } from "react";
import { api } from "../services/api.js";

export default function Tutor() {
  const [msgs, setMsgs] = useState([
    { who: "ai", text: "Ask for a hint, a concept explained, or paste an error you cannot fix." },
  ]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);

  const send = async (e) => {
    e.preventDefault();
    if (!text.trim() || busy) return;
    const q = text;
    setText("");
    setBusy(true);
    setMsgs((m) => [...m, { who: "you", text: q }]);
    try {
      const { reply } = await api.askTutor(q);
      setMsgs((m) => [...m, { who: "ai", text: reply }]);
    } catch (err) {
      setMsgs((m) => [...m, { who: "ai", text: err.message || "Tutor is unavailable right now." }]);
    }
    setBusy(false);
  };

  return (
    <>
      <h1>AI tutor</h1>
      <p className="sub">Hints and explanations without giving the whole answer away.</p>
      <div className="card">
        <div className="chat" aria-live="polite">
          {msgs.map((m, i) => (
            <div key={i} className={`msg ${m.who}`}>{m.text}</div>
          ))}
        </div>
        <form className="form" onSubmit={send}>
          <input
            aria-label="Your question"
            placeholder="Why does my solution time out?"
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
          <button disabled={busy}>{busy ? "…" : "Send"}</button>
        </form>
      </div>
    </>
  );
}

import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api.js";

export default function Login() {
  const nav = useNavigate();
  const [mode, setMode] = useState("login");
  const [f, setF] = useState({ name: "", email: "", password: "" });
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setErr("");
    try {
      const { token } = mode === "login" ? await api.login(f.email, f.password) : await api.register(f.name, f.email, f.password);
      localStorage.setItem("cb_token", token); nav("/");
    } catch (x) { setErr(x.message); } finally { setBusy(false); }
  };

  return (
    <div className="login">
      <form className="card" onSubmit={submit}>
        <h1>{mode === "login" ? "Practice with a plan" : "Create your account"}</h1>
        <p className="sub">Code, track what you have solved, and see which topics need work.</p>
        {mode === "register" && <><label htmlFor="name">Name</label><input id="name" required value={f.name} onChange={set("name")} /></>}
        <label htmlFor="email">Email</label>
        <input id="email" type="email" required value={f.email} onChange={set("email")} />
        <label htmlFor="pw">Password</label>
        <input id="pw" type="password" required minLength={mode === "register" ? 8 : undefined} value={f.password} onChange={set("password")} />
        {err && <p className="err" role="alert">{err}</p>}
        <p className="mt"><button disabled={busy}>{busy ? "Please wait" : mode === "login" ? "Sign in" : "Create account"}</button></p>
        <p><button type="button" className="ghost" onClick={() => { setMode(mode === "login" ? "register" : "login"); setErr(""); }}>
          {mode === "login" ? "New here? Create an account" : "Have an account? Sign in"}</button></p>
      </form>
    </div>
  );
}

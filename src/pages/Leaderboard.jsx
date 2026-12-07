import { useEffect, useState } from "react";
import { api } from "../services/api.js";

export default function Leaderboard() {
  const [rows, setRows] = useState(null);
  useEffect(() => { api.getLeaderboard().then(setRows).catch(() => setRows([])); }, []);
  if (!rows) return <p>Loading rankings</p>;
  return (
    <>
      <h1>Rankings</h1>
      <p className="sub">Ranked by XP from first-time Accepted solutions (Easy 10, Medium 20, Hard 40).</p>
      <div className="card">{rows.length ? <ol className="list">{rows.map((r, i) => <li className="row" key={i}><span>{i + 1}. {r.name}</span><strong>{r.xp} XP</strong></li>)}</ol> : <p className="sub">No ranked users yet.</p>}</div>
    </>
  );
}

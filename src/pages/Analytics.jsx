import { useEffect, useState } from "react";
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, BarChart, Bar } from "recharts";
import { api } from "../services/api.js";
import TopicMarks from "../components/TopicMarks.jsx";

export default function Analytics() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.getAnalytics().then(setD).catch((e) => setErr(e.message)); }, []);
  if (err) return <p className="err" role="alert">{err}</p>;
  if (!d) return <p>Loading your report</p>;
  const any = d.weekly.some((w) => w.submissions > 0);
  const weak = d.topics.filter((t) => t.accuracy !== null && t.accuracy < 50).map((t) => t.topic);

  return (
    <>
      <h1>Performance report</h1>
      <p className="sub">{!d.topics.length ? "Submit solutions to see your accuracy by topic." : weak.length ? `Needs work: ${weak.join(", ")}.` : "No weak topics found yet."}</p>
      <div className="grid g2">
        <section className="card"><h2>Accuracy, last 7 days</h2>
          {!any ? <p className="sub">No submissions this week.</p> : (
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={d.weekly}><CartesianGrid stroke="#d5daea" /><XAxis dataKey="day" /><YAxis domain={[0, 100]} unit="%" /><Tooltip />
                <Line type="monotone" dataKey="accuracy" stroke="#1a2466" strokeWidth={3} connectNulls={false} /></LineChart>
            </ResponsiveContainer>)}
        </section>
        <section className="card"><h2>Accepted per day</h2>
          {!any ? <p className="sub">No submissions this week.</p> : (
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={d.weekly}><CartesianGrid stroke="#d5daea" /><XAxis dataKey="day" /><YAxis allowDecimals={false} /><Tooltip />
                <Bar dataKey="accepted" fill="#ffd84d" /></BarChart>
            </ResponsiveContainer>)}
        </section>
      </div>
      <section className="card mt"><h2>Topic accuracy</h2><p className="sub">Accepted submissions divided by all submissions in the topic.</p>
        <TopicMarks scores={d.topics} minSubmissions={d.min_submissions} /></section>
    </>
  );
}

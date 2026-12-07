import json, os, re, sqlite3, threading, datetime as dt
from functools import wraps
from zoneinfo import ZoneInfo
import jwt
from flask import Flask, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash
import judge
from problems import PROBLEMS

JWT_SECRET = os.environ.get("JWT_SECRET") or "dev-only-change-me-in-production"
DB_PATH = os.environ.get("DATABASE_PATH", "codebooks.db")
TZ = ZoneInfo(os.environ.get("APP_TZ", "Asia/Kolkata"))
SLOTS = threading.BoundedSemaphore(int(os.environ.get("MAX_CONCURRENT_JOBS", "4")))
XP = {"Easy": 10, "Medium": 20, "Hard": 40}
MIN_SUBMISSIONS_FOR_ACCURACY = 3
app = Flask(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, password_hash TEXT NOT NULL,
  xp INTEGER NOT NULL DEFAULT 0, is_demo INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS problems(id TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS submissions(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), problem_id TEXT NOT NULL REFERENCES problems(id),
  language TEXT NOT NULL, code TEXT NOT NULL, verdict TEXT NOT NULL, passed INTEGER, total INTEGER, runtime_ms REAL, memory_kb INTEGER,
  est_time TEXT, est_space TEXT, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_sub_user ON submissions(user_id, created_at DESC);
CREATE TABLE IF NOT EXISTS user_progress(user_id INTEGER NOT NULL REFERENCES users(id), problem_id TEXT NOT NULL REFERENCES problems(id),
  first_accepted_at TEXT NOT NULL, submission_id INTEGER, PRIMARY KEY(user_id, problem_id));
CREATE TABLE IF NOT EXISTS daily_activity(user_id INTEGER NOT NULL REFERENCES users(id), day TEXT NOT NULL,
  submissions INTEGER NOT NULL DEFAULT 0, accepted INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(user_id, day));
"""

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH); g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON"); g.db.execute("PRAGMA journal_mode=WAL")
    return g.db

@app.teardown_appcontext
def close(_): d = g.pop("db", None); d and d.close()

def init_db():
    c = sqlite3.connect(DB_PATH); c.executescript(SCHEMA)
    for p in PROBLEMS: c.execute("INSERT INTO problems(id,data) VALUES(?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data", (p["id"], json.dumps(p)))
    c.commit(); c.close()

def err(code, msg, status): return jsonify({"error": {"code": code, "message": msg}}), status

def now(): return dt.datetime.now(TZ)
def today(): return now().date()

def auth(f):
    @wraps(f)
    def w(*a, **k):
        h = request.headers.get("Authorization", "")
        try: g.uid = int(jwt.decode(h.removeprefix("Bearer "), JWT_SECRET, algorithms=["HS256"])["sub"])
        except Exception: return err("unauthorized", "Please sign in again.", 401)
        if not db().execute("SELECT 1 FROM users WHERE id=?", (g.uid,)).fetchone(): return err("unauthorized", "Account not found.", 401)
        return f(*a, **k)
    return w

def problems():  return {r["id"]: json.loads(r["data"]) for r in db().execute("SELECT id,data FROM problems")}
def public(p, solved=None):
    d = {k: p[k] for k in ("id", "title", "difficulty", "topic", "description", "constraints", "function", "time_limit_ms", "memory_limit_mb", "languages")}
    d["starter"] = {l: judge.starter(l, p["function"]) for l in p["languages"]}
    d["samples"] = [{"input": judge.fmt_input(p["function"], s["args"]), "output": judge.show(s["expected"])} for s in p["samples"]]
    d["hint_count"] = len(p["hints"]); d["solved"] = solved
    return d

# ---------- streaks: a day counts only if it has >=1 ACCEPTED submission (login alone never counts) ----------
def streaks(days, t):
    cur, d = 0, t if t in days else t - dt.timedelta(days=1)
    while d in days: cur += 1; d -= dt.timedelta(days=1)
    longest = run = 0; prev = None
    for x in sorted(days):
        run = run + 1 if prev and (x - prev).days == 1 else 1; longest = max(longest, run); prev = x
    return cur, longest

def level(xp): return xp // 100 + 1

def stats(uid):
    P = problems()
    solved = db().execute("SELECT problem_id,first_accepted_at FROM user_progress WHERE user_id=?", (uid,)).fetchall()
    by = {"Easy": 0, "Medium": 0, "Hard": 0}
    for r in solved: by[P[r["problem_id"]]["difficulty"]] += 1
    tot = {k: sum(1 for p in P.values() if p["difficulty"] == k) for k in by}
    days = {dt.date.fromisoformat(r["day"]) for r in db().execute("SELECT day FROM daily_activity WHERE user_id=? AND accepted>0", (uid,))}
    cur, longest = streaks(days, today()); xp = db().execute("SELECT xp FROM users WHERE id=?", (uid,)).fetchone()["xp"]
    return {"solved": len(solved), "by_difficulty": by, "totals": tot, "total_problems": len(P),
            "completion_pct": round(100 * len(solved) / len(P), 1) if P else 0, "streak": cur, "longest_streak": longest, "xp": xp, "level": level(xp)}

# ---------- auth ----------
@app.post("/api/auth/register")
def register():
    b = request.get_json(silent=True) or {}
    email, name, pw = str(b.get("email", "")).strip().lower(), str(b.get("name", "")).strip(), str(b.get("password", ""))
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email): return err("validation", "Enter a valid email address.", 400)
    if not 1 <= len(name) <= 60: return err("validation", "Enter your name (up to 60 characters).", 400)
    if len(pw) < 8: return err("validation", "Password must be at least 8 characters.", 400)
    try: cur = db().execute("INSERT INTO users(email,name,password_hash,created_at) VALUES(?,?,?,?)", (email, name, generate_password_hash(pw), now().isoformat()))
    except sqlite3.IntegrityError: return err("conflict", "An account with this email already exists.", 409)
    db().commit(); return token(cur.lastrowid, name), 201

def token(uid, name):
    t = jwt.encode({"sub": str(uid), "exp": now() + dt.timedelta(days=7)}, JWT_SECRET, algorithm="HS256")
    return jsonify({"token": t, "user": {"id": uid, "name": name}})

@app.post("/api/auth/login")
def login():
    b = request.get_json(silent=True) or {}
    u = db().execute("SELECT * FROM users WHERE email=?", (str(b.get("email", "")).strip().lower(),)).fetchone()
    if not u or not check_password_hash(u["password_hash"], str(b.get("password", ""))): return err("invalid_credentials", "Email or password is incorrect.", 401)
    return token(u["id"], u["name"])

@app.get("/api/users/me")
@auth
def me():
    u = db().execute("SELECT name,email FROM users WHERE id=?", (g.uid,)).fetchone(); s = stats(g.uid)
    rank = db().execute("SELECT COUNT(*)+1 FROM users WHERE xp>(SELECT xp FROM users WHERE id=?) AND is_demo=0", (g.uid,)).fetchone()[0]
    return jsonify({"name": u["name"], "email": u["email"], "rank": rank, **s})

# ---------- problems ----------
@app.get("/api/problems")
@auth
def list_problems():
    done = {r["problem_id"] for r in db().execute("SELECT problem_id FROM user_progress WHERE user_id=?", (g.uid,))}
    return jsonify([{k: p[k] for k in ("id", "title", "difficulty", "topic")} | {"solved": p["id"] in done} for p in problems().values()])

def get_problem(pid):
    r = db().execute("SELECT data FROM problems WHERE id=?", (pid,)).fetchone(); return json.loads(r["data"]) if r else None

@app.get("/api/problems/<pid>")
@auth
def one_problem(pid):
    p = get_problem(pid)
    if not p: return err("not_found", "Problem not found.", 404)
    s = db().execute("SELECT 1 FROM user_progress WHERE user_id=? AND problem_id=?", (g.uid, pid)).fetchone() is not None
    return jsonify(public(p, s))

@app.get("/api/problems/<pid>/hints")
@auth
def hints(pid):
    p = get_problem(pid)
    return jsonify({"hints": p["hints"]}) if p else err("not_found", "Problem not found.", 404)

# ---------- run / submit ----------
def execute(submit):
    b = request.get_json(silent=True) or {}
    p, lang, code = get_problem(str(b.get("problem_id", ""))), b.get("language"), b.get("code")
    if not p: return err("not_found", "Problem not found.", 404)
    if lang not in p["languages"]: return err("validation", f"Language not supported for this problem. Use: {', '.join(p['languages'])}.", 400)
    if not isinstance(code, str) or not code.strip(): return err("validation", "Write some code first.", 400)
    if len(code) > 50_000: return err("validation", "Code is too long (limit 50,000 characters).", 400)
    tests = [dict(t, hidden=False) for t in p["samples"]] + ([dict(t, hidden=True) for t in p["hidden"]] if submit else [])
    if not SLOTS.acquire(timeout=5): return err("infrastructure", "The judge is busy. Try again in a few seconds.", 503)
    try: res = judge.evaluate(p, lang, code, tests, p["time_limit_ms"], p["memory_limit_mb"])
    except judge.InfraError as e: return err("infrastructure", f"Code execution service unavailable: {e}", 503)
    finally: SLOTS.release()
    res["kind"] = "submit" if submit else "run"
    if not submit: return jsonify(res)
    est_t, est_s = (str(b.get("est_time") or "")[:40] or None), (str(b.get("est_space") or "")[:40] or None)
    c = db(); ts = now(); day = ts.date().isoformat(); acc = res["verdict"] == "Accepted"
    cur = c.execute("INSERT INTO submissions(user_id,problem_id,language,code,verdict,passed,total,runtime_ms,memory_kb,est_time,est_space,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (g.uid, p["id"], lang, code, res["verdict"], res["passed"], res["total"], res["runtime_ms"], res["memory_kb"], est_t, est_s, ts.isoformat()))
    c.execute("INSERT INTO daily_activity(user_id,day,submissions,accepted) VALUES(?,?,1,?) ON CONFLICT(user_id,day) DO UPDATE SET submissions=submissions+1, accepted=accepted+?", (g.uid, day, int(acc), int(acc)))
    first = False
    if acc and c.execute("INSERT OR IGNORE INTO user_progress VALUES(?,?,?,?)", (g.uid, p["id"], ts.isoformat(), cur.lastrowid)).rowcount:
        c.execute("UPDATE users SET xp=xp+? WHERE id=?", (XP[p["difficulty"]], g.uid)); first = True
    c.commit()
    res.update(submission_id=cur.lastrowid, first_solve=first, xp_earned=XP[p["difficulty"]] if first else 0,
               complexity={"time": est_t, "space": est_s, "source": "self-reported"})
    return jsonify(res)

@app.post("/api/code/run")
@auth
def run(): return execute(False)

@app.post("/api/code/submit")
@auth
def submit(): return execute(True)

# ---------- progress ----------
@app.get("/api/submissions")
@auth
def submissions():
    P = problems(); lim = min(int(request.args.get("limit", 50)), 200)
    rows = db().execute("SELECT id,problem_id,language,verdict,passed,total,runtime_ms,memory_kb,est_time,est_space,created_at FROM submissions WHERE user_id=? ORDER BY created_at DESC LIMIT ?", (g.uid, lim)).fetchall()
    return jsonify([dict(r) | {"title": P.get(r["problem_id"], {}).get("title", r["problem_id"])} for r in rows])

@app.get("/api/submissions/<int:sid>")
@auth
def one_submission(sid):
    """Return a single submission including the exact stored source code. Only the owner may access it."""
    r = db().execute("SELECT * FROM submissions WHERE id=?", (sid,)).fetchone()
    if not r: return err("not_found", "Submission not found.", 404)
    if r["user_id"] != g.uid: return err("forbidden", "You can only view your own submissions.", 403)
    P = problems(); p = P.get(r["problem_id"])
    return jsonify({
        "id": r["id"], "problem_id": r["problem_id"], "language": r["language"], "code": r["code"],
        "verdict": r["verdict"], "passed": r["passed"], "total": r["total"],
        "runtime_ms": r["runtime_ms"], "memory_kb": r["memory_kb"],
        "est_time": r["est_time"], "est_space": r["est_space"], "created_at": r["created_at"],
        "title": p["title"] if p else r["problem_id"],
        "difficulty": p["difficulty"] if p else None, "topic": p["topic"] if p else None,
    })

@app.get("/api/progress")
@auth
def progress(): return jsonify(stats(g.uid))

@app.get("/api/progress/solved")
@auth
def solved():
    P = problems()
    rows = db().execute("SELECT problem_id,first_accepted_at FROM user_progress WHERE user_id=? ORDER BY first_accepted_at DESC", (g.uid,))
    return jsonify([{"id": r["problem_id"], "title": P[r["problem_id"]]["title"], "difficulty": P[r["problem_id"]]["difficulty"],
                     "topic": P[r["problem_id"]]["topic"], "solved_at": r["first_accepted_at"], "status": "Solved"} for r in rows])

@app.get("/api/progress/activity")
@auth
def activity():
    since = (today() - dt.timedelta(days=364)).isoformat()
    rows = db().execute("SELECT day,submissions,accepted FROM daily_activity WHERE user_id=? AND day>=? ORDER BY day", (g.uid, since))
    return jsonify([dict(r) for r in rows])

@app.get("/api/analytics")
@auth
def analytics():
    P = problems(); s = stats(g.uid); topics = {}
    for r in db().execute("SELECT problem_id,verdict FROM submissions WHERE user_id=?", (g.uid,)):
        t = topics.setdefault(P[r["problem_id"]]["topic"], [0, 0]); t[0] += 1; t[1] += r["verdict"] == "Accepted"
    topic_rows = [{"topic": k, "submissions": n, "accepted": a,
                   "accuracy": round(100 * a / n) if n >= MIN_SUBMISSIONS_FOR_ACCURACY else None} for k, (n, a) in sorted(topics.items())]
    since = (today() - dt.timedelta(days=6)).isoformat(); act = {r["day"]: r for r in db().execute("SELECT * FROM daily_activity WHERE user_id=? AND day>=?", (g.uid, since))}
    weekly = []
    for i in range(7):
        d = today() - dt.timedelta(days=6 - i); r = act.get(d.isoformat())
        weekly.append({"day": d.strftime("%a"), "submissions": r["submissions"] if r else 0, "accepted": r["accepted"] if r else 0,
                       "accuracy": round(100 * r["accepted"] / r["submissions"]) if r and r["submissions"] else None})
    return jsonify({"topics": topic_rows, "weekly": weekly, "by_difficulty": s["by_difficulty"], "totals": s["totals"], "min_submissions": MIN_SUBMISSIONS_FOR_ACCURACY})

@app.get("/api/leaderboard")
@auth
def leaderboard():
    rows = db().execute("SELECT name,xp FROM users WHERE is_demo=0 ORDER BY xp DESC, id LIMIT 20").fetchall()
    return jsonify([dict(r) for r in rows])

# ---------- AI tutor (rule-based hints; no external API needed) ----------
_TUTOR_REPLIES = [
    (["timeout", "tle", "time limit", "slow"],
     "If you are timing out, look for nested loops over the full input. Can a hash map, set, or prefix turn an O(n²) scan into O(n)? Write the brute force first, then ask what repeated work you could store."),
    (["memory", "mle", "out of memory"],
     "Memory limit exceeded usually means you stored more than needed. Prefer in-place updates, generators, or streaming over keeping every intermediate list."),
    (["wrong answer", "wa", "incorrect", "failed"],
     "Re-check edge cases: empty input, single element, duplicates, negatives, and the maximum constraint size. Print your intermediate state on the sample that fails."),
    (["two sum", "complement", "pair"],
     "For two-sum style problems, store values you have already seen in a hash map. For each number x, look up target − x in O(1)."),
    (["recursion", "stack overflow", "dfs"],
     "Deep recursion can blow the call stack. Prefer an explicit stack/queue, or add memoization so overlapping subproblems are not recomputed."),
    (["hint", "stuck", "help", "how"],
     "Start with the smallest example and solve it by hand. Name the pattern (two pointers, sliding window, hash map, DFS/BFS, DP). Implement the brute force, then optimize the bottleneck."),
    (["complexity", "big o", "o(n)"],
     "Count how many times the inner work runs relative to n. Nested loops over n are O(n²); a single pass with a hash map is usually O(n) time and O(n) space."),
]

@app.post("/api/tutor")
@auth
def tutor():
    msg = (request.get_json(silent=True) or {}).get("message") or ""
    low = msg.lower()
    reply = "Write the brute force first, then ask what repeated work you could store. A hash map often turns repeated scans into O(1) lookups. Share an error message or the problem name for a more specific hint."
    for keys, text in _TUTOR_REPLIES:
        if any(k in low for k in keys):
            reply = text
            break
    return jsonify({"reply": reply})

init_db()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, threaded=True)

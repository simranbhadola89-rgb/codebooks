# CodeBooks (AlgoSpark)

React (Vite) frontend + Flask/SQLite backend with a LeetCode-style function judge.

## Quick start (Windows)

1. **Backend** — double-click `start-backend.bat`
2. **Frontend** — double-click `start-frontend.bat` (second window)
3. Open **http://localhost:5173** → Create account → Practice

You need **Python 3.10+**, **Node.js**, and optionally **g++** (C++) and a **JDK** (Java).

## Manual start

**Backend (Windows)**
```bat
cd backend
pip install -r requirements.txt
set JWT_SECRET=dev-only-change-me-in-production
set CODEBOOKS_UNSAFE_LOCAL=1
python app.py
```

**Backend (Linux / macOS)**
```bash
cd backend
pip install -r requirements.txt
export JWT_SECRET=dev-only-change-me-in-production
export CODEBOOKS_UNSAFE_LOCAL=1
python app.py
```

**Frontend** (new terminal)
```
npm install
npm run dev
```

## Features

| Feature | Details |
|---------|---------|
| Auth | Register / Login (JWT) |
| Practice | Problem list + code editor |
| Run / Submit | Sample tests vs all tests (hidden tests never sent to client) |
| XP / Levels | Easy 10 · Medium 20 · Hard 40 · Level = XP/100 + 1 |
| Streak | Day counts only if at least one Accepted submission |
| Progress | Solved list + activity + clickable submission history |
| Submission review | Open any past submission to see exact stored code |
| Analytics | Topic accuracy + weekly chart |
| AI tutor | Rule-based hints |
| Rankings | Leaderboard by XP |

Languages: **Python**, **C++**, and **Java** (install g++ for C++, JDK for Java).

## Project layout

```
backend/app.py       API, auth, SQLite, progress/XP, tutor, submissions
backend/judge.py     Starter code, harness, sandbox (Docker or local) — Python/C++/Java
backend/problems.py  Problem bank (53 problems)
src/pages/           Dashboard, Practice, Editor, Progress, Submission, Analytics, Tutor, Leaderboard, Login
src/components/      Layout, Results, TopicMarks
src/services/api.js  All API calls
```

## Notes

- **No Docker required for local use.** If Docker is missing, the judge runs code on your machine automatically (dev only).
- Run = sample tests only. Submit = samples + hidden tests.
- Complexity fields are self-reported and not verified.
- Do not use unsafe local mode on a public server.
- Java solutions use a `class Solution` with a public method (same style as Python/C++), not a `main` entry point.
- Submission history rows link to `/submissions/:id` which loads the exact stored source code.

## Adding a problem

Edit `backend/problems.py` (function signature, samples, hidden tests, hints). Starter code is generated from the signature. Include `"java"` in the problem's `languages` list.

// All backend calls. The Vite dev server proxies /api to the Flask server (see vite.config.js).
export class ApiError extends Error {
  constructor(message, code, status) { super(message); this.code = code; this.status = status; }
}

async function http(path, { method = "GET", body } = {}) {
  let res;
  try {
    res = await fetch(`/api${path}`, {
      method,
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${localStorage.getItem("cb_token") || ""}` },
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError("Cannot reach the server. Check that the backend is running.", "network", 0);
  }
  const data = await res.json().catch(() => ({}));
  if (res.status === 401 && !path.startsWith("/auth/")) { localStorage.removeItem("cb_token"); window.location.assign("/login"); }
  if (!res.ok) throw new ApiError(data.error?.message || "Something went wrong.", data.error?.code, res.status);
  return data;
}

export const api = {
  register: (name, email, password) => http("/auth/register", { method: "POST", body: { name, email, password } }),
  login: (email, password) => http("/auth/login", { method: "POST", body: { email, password } }),
  getMe: () => http("/users/me"),
  getProblems: () => http("/problems"),
  getProblem: (id) => http(`/problems/${id}`),
  getHints: (id) => http(`/problems/${id}/hints`),
  run: (problem_id, language, code) => http("/code/run", { method: "POST", body: { problem_id, language, code } }),
  submit: (problem_id, language, code, est_time, est_space) =>
    http("/code/submit", { method: "POST", body: { problem_id, language, code, est_time, est_space } }),
  getSubmissions: () => http("/submissions"),
  getSubmission: (id) => http(`/submissions/${id}`),
  getProgress: () => http("/progress"),
  getSolved: () => http("/progress/solved"),
  getActivity: () => http("/progress/activity"),
  getAnalytics: () => http("/analytics"),
  getLeaderboard: () => http("/leaderboard"),
  askTutor: (message) => http("/tutor", { method: "POST", body: { message } }),
};

import { Routes, Route, Navigate } from "react-router-dom";
import Layout from "./components/Layout.jsx";
import Login from "./pages/Login.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Practice from "./pages/Practice.jsx";
import Editor from "./pages/Editor.jsx";
import Progress from "./pages/Progress.jsx";
import Analytics from "./pages/Analytics.jsx";
import Tutor from "./pages/Tutor.jsx";
import Leaderboard from "./pages/Leaderboard.jsx";
import Submission from "./pages/Submission.jsx";

const Guard = ({ children }) => (localStorage.getItem("cb_token") ? children : <Navigate to="/login" replace />);

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Guard><Layout /></Guard>}>
        <Route index element={<Dashboard />} />
        <Route path="practice" element={<Practice />} />
        <Route path="practice/:id" element={<Editor />} />
        <Route path="progress" element={<Progress />} />
        <Route path="submissions/:sid" element={<Submission />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="tutor" element={<Tutor />} />
        <Route path="leaderboard" element={<Leaderboard />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

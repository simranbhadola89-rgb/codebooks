import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import { api } from "../services/api.js";

const links = [
  ["/", "Dashboard"],
  ["/practice", "Practice"],
  ["/progress", "Progress"],
  ["/analytics", "Analytics"],
  ["/tutor", "AI tutor"],
  ["/leaderboard", "Rankings"],
];

export default function Layout() {
  const nav = useNavigate();
  const [me, setMe] = useState(null);
  useEffect(() => { api.getMe().then(setMe); }, []);
  const logout = () => { localStorage.removeItem("cb_token"); nav("/login"); };

  return (
    <div className="shell">
      <aside className="rail">
        <div className="brand">Code<span>Books</span></div>
        <nav aria-label="Main">
          {links.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => (isActive ? "active" : "")}>{label}</NavLink>
          ))}
        </nav>
        {me && (
          <div className="me">
            {me.name} · Level {me.level}<br />{me.xp} XP
            <br /><button className="ghost" onClick={logout}>Log out</button>
          </div>
        )}
      </aside>
      <main><Outlet /></main>
    </div>
  );
}

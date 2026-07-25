import { Outlet, Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Layout() {
  const { user, logout, isAdmin } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">Lead<span className="dot">·</span>Platform</div>
        <div className="sidebar-role">{isAdmin ? 'Admin' : 'Member'} console</div>
        <div className="sidebar-user">{user?.first_name || user?.username}</div>
        <div className="sidebar-spacer" />
        <button
          className="sidebar-logout"
          onClick={() => {
            logout();
            navigate('/login');
          }}
        >
          Sign out
        </button>
      </aside>
      <div className="main-area">
        <Outlet />
      </div>
    </div>
  );
}

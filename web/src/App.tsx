import type { ReactNode } from "react";
import { Link, Navigate, NavLink, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./auth";
import BookingPage from "./pages/BookingPage";
import { LoginPage, RegisterPage } from "./pages/AuthPages";
import MyBookings from "./pages/MyBookings";
import TourDetailPage from "./pages/TourDetailPage";
import TourList from "./pages/TourList";

function RequireLogin({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <p className="muted">Đang tải...</p>;
  if (!user) return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  return <>{children}</>;
}

export default function App() {
  const { user, logout } = useAuth();
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          TourHub
        </Link>
        <nav>
          <NavLink to="/">Tour</NavLink>
          {user ? (
            <>
              <NavLink to="/my-bookings">Đơn của tôi</NavLink>
              <span className="muted">Chào, {user.full_name}</span>
              <button className="link" onClick={logout}>
                Đăng xuất
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login">Đăng nhập</NavLink>
              <NavLink to="/register">Đăng ký</NavLink>
            </>
          )}
        </nav>
      </header>
      <main className="container">
        <Routes>
          <Route path="/" element={<TourList />} />
          <Route path="/tours/:slug" element={<TourDetailPage />} />
          <Route
            path="/tours/:slug/book/:departureId"
            element={
              <RequireLogin>
                <BookingPage />
              </RequireLogin>
            }
          />
          <Route
            path="/my-bookings"
            element={
              <RequireLogin>
                <MyBookings />
              </RequireLogin>
            }
          />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="*" element={<p>Không tìm thấy trang.</p>} />
        </Routes>
      </main>
    </>
  );
}

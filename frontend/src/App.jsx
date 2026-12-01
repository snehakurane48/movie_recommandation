import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Header from "./components/Layout/Header";
import Spinner from "./components/UI/Spinner";
import { AuthProvider, useAuth } from "./hooks/useAuth";
import Chat from "./pages/Chat";
import Dashboard from "./pages/Dashboard";
import Genres from "./pages/Genres";
import Login from "./pages/Login";
import MovieDetail from "./pages/MovieDetail";
import Movies from "./pages/Movies";
import Profile from "./pages/Profile";
import Register from "./pages/Register";
import Watchlist from "./pages/Watchlist";

function ProtectedLayout({ children }) {
  const { user, token, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Spinner size="lg" />
      </div>
    );
  }
  if (!token || !user) {
    return <Navigate to="/login" replace />;
  }
  return (
    <div className="min-h-screen bg-background text-onSurface">
      <Header />
      {children}
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route
            path="/dashboard"
            element={
              <ProtectedLayout>
                <Dashboard />
              </ProtectedLayout>
            }
          />
          <Route
            path="/movies"
            element={
              <ProtectedLayout>
                <Movies />
              </ProtectedLayout>
            }
          />
          <Route
            path="/genres"
            element={
              <ProtectedLayout>
                <Genres />
              </ProtectedLayout>
            }
          />
          <Route
            path="/chat"
            element={
              <ProtectedLayout>
                <Chat />
              </ProtectedLayout>
            }
          />
          <Route
            path="/movie/:id"
            element={
              <ProtectedLayout>
                <MovieDetail />
              </ProtectedLayout>
            }
          />
          <Route
            path="/watchlist"
            element={
              <ProtectedLayout>
                <Watchlist />
              </ProtectedLayout>
            }
          />
          <Route
            path="/profile"
            element={
              <ProtectedLayout>
                <Profile />
              </ProtectedLayout>
            }
          />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

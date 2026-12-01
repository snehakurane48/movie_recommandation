import { createContext, useContext, useEffect, useState } from "react";
import { getCurrentUser, loginUser, registerUser } from "../services/authService";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem("access_token"));
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem("auth_user");
    try {
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(Boolean(token));

  useEffect(() => {
    let active = true;
    if (!token) {
      setLoading(false);
      return;
    }
    getCurrentUser()
      .then((res) => {
        if (active) {
          setUser(res.data);
          localStorage.setItem("auth_user", JSON.stringify(res.data));
        }
      })
      .catch(() => {
        if (active) {
          localStorage.removeItem("access_token");
          localStorage.removeItem("auth_user");
          setToken(null);
          setUser(null);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token]);

  const login = async (email, password) => {
    const res = await loginUser(email, password);
    const { access_token, user: userData } = res.data;
    localStorage.setItem("access_token", access_token);
    localStorage.setItem("auth_user", JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
    return userData;
  };

  const register = async (email, password, displayName) => {
    const res = await registerUser(email, password, displayName);
    const { access_token, user: userData } = res.data;
    localStorage.setItem("access_token", access_token);
    localStorage.setItem("auth_user", JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
    return userData;
  };

  const logout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("auth_user");
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}

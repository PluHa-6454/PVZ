import { useCallback, useEffect, useMemo, useState } from "react";

import { clearToken, getToken, setToken } from "../api/client";
import { fetchMe, loginRequest, logoutRequest } from "../api/endpoints";
import { AuthContext } from "./context";

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [status, setStatus] = useState(() =>
    getToken() ? "loading" : "anonymous"
  );

  useEffect(() => {
    if (!getToken()) return undefined;

    let active = true;
    fetchMe()
      .then((profile) => {
        if (!active) return;
        setUser(profile);
        setStatus("authenticated");
      })
      .catch(() => {
        if (!active) return;
        clearToken();
        setUser(null);
        setStatus("anonymous");
      });

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const handleUnauthorized = () => {
      setUser(null);
      setStatus("anonymous");
    };

    window.addEventListener("pvz:unauthorized", handleUnauthorized);
    return () => {
      window.removeEventListener("pvz:unauthorized", handleUnauthorized);
    };
  }, []);

  const login = useCallback(async (username, password) => {
    const response = await loginRequest(username, password);
    setToken(response.access_token);
    setUser(response.user);
    setStatus("authenticated");
    return response.user;
  }, []);

  const logout = useCallback(async () => {
    try {
      await logoutRequest();
    } catch {
      // Токен всё равно удаляем локально.
    } finally {
      clearToken();
      setUser(null);
      setStatus("anonymous");
    }
  }, []);

  const value = useMemo(
    () => ({ user, status, login, logout }),
    [user, status, login, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

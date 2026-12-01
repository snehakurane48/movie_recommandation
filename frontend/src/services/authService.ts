import { apiClient } from "./apiClient";

export const loginUser = (email: string, password: string) =>
  apiClient.post("/api/v1/auth/login", { email, password });

export const registerUser = (
  email: string,
  password: string,
  displayName?: string
) =>
  apiClient.post("/api/v1/auth/register", {
    email,
    password,
    display_name: displayName || undefined,
  });

export const getCurrentUser = () => apiClient.get("/api/v1/auth/me");

// src/services/watchlistService.ts
import { apiClient } from "./apiClient";

export const getWatchlist = () => apiClient.get("/api/v1/watchlist/");
export const addToWatchlist = (movieId: number) =>
  apiClient.post("/api/v1/watchlist/", { movie_id: movieId });
export const removeFromWatchlist = (watchId: number) =>
  apiClient.delete(`/api/v1/watchlist/${watchId}`);

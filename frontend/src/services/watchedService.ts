import { apiClient } from "./apiClient";

export const getWatched = () => apiClient.get("/api/v1/watched/");

export const markWatched = (movieId: number) =>
  apiClient.post("/api/v1/watched/", { movie_id: movieId });

export const unmarkWatched = (movieId: number) =>
  apiClient.delete(`/api/v1/watched/${movieId}`);

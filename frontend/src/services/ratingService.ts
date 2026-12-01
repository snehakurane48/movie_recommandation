// src/services/ratingService.ts
import { apiClient } from "./apiClient";

export const addRating = (movieId: number, rating: number) =>
  apiClient.post("/api/v1/ratings/", { movie_id: movieId, rating });

export const getUserRatings = () => apiClient.get("/api/v1/ratings/");

export const deleteRating = (ratingId: number) =>
  apiClient.delete(`/api/v1/ratings/${ratingId}`);

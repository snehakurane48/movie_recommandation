// src/services/movieService.ts
import { apiClient } from "./apiClient";

export const getMovies = (params?: Record<string, any>) =>
  apiClient.get("/api/v1/movies/", { params });

export const getMovie = (id: number) =>
  apiClient.get(`/api/v1/movies/${id}`);

export const getTrending = (params?: Record<string, any>) =>
  apiClient.get("/api/v1/movies/trending", { params });

export const getPopular = (params?: Record<string, any>) =>
  apiClient.get("/api/v1/movies/popular", { params });

export const getNowPlaying = (params?: Record<string, any>) =>
  apiClient.get("/api/v1/movies/now-playing", { params });

export const getTopRated = (params?: Record<string, any>) =>
  apiClient.get("/api/v1/movies/top-rated", { params });

export const getUpcoming = (params?: Record<string, any>) =>
  apiClient.get("/api/v1/movies/upcoming", { params });

export const searchMovies = (query: string, params?: Record<string, any>) =>
  apiClient.get("/api/v1/movies/search", { params: { ...params, query } });

export const getGenres = () => apiClient.get("/api/v1/movies/genres");

export const getMoviesByGenre = (genreId: number, params?: Record<string, any>) =>
  apiClient.get(`/api/v1/movies/genre/${genreId}`, { params });

export const getHybridRecommendations = (limit = 12) =>
  apiClient.get("/api/v1/recommendations/hybrid", { params: { limit } });

export const getSimilarMovies = (movieId: number, limit = 8) =>
  apiClient.get(`/api/v1/recommendations/similar/${movieId}`, { params: { limit } });

export const getBecauseYouWatched = (limit = 10) =>
  apiClient.get("/api/v1/recommendations/because-you-watched", { params: { limit } });

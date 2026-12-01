import { apiClient } from "./apiClient";

export const createInteraction = (
  movieId: number,
  type: "like" | "dislike" | "view"
) => apiClient.post("/api/v1/interactions/", { movie_id: movieId, type });

export const getInteractions = () => apiClient.get("/api/v1/interactions/");

export const deleteInteraction = (interactionId: number) =>
  apiClient.delete(`/api/v1/interactions/${interactionId}`);

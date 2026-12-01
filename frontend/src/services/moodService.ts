import { apiClient } from "./apiClient";

export const getMoods = () => apiClient.get("/api/v1/moods");

export const getMoodRecommendations = (payload: {
  mood?: string;
  text?: string;
  limit?: number;
}) => apiClient.post("/api/v1/recommendations/mood", payload);

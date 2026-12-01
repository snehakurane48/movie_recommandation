import { apiClient } from "./apiClient";

export const sendChatMessage = (
  message: string,
  conversationId: number | null = null,
  limit = 5
) =>
  apiClient.post("/api/v1/agent/chat", {
    message,
    conversation_id: conversationId,
    limit,
  });

export const getConversations = () =>
  apiClient.get("/api/v1/agent/conversations");

export const getConversationHistory = (conversationId: number) =>
  apiClient.get(`/api/v1/agent/conversations/${conversationId}`);

import axiosInstance from "@/lib/axiosInstance";
import type { ChatExchange, Conversation, ConversationDetail, Page, PageParams } from "@/types";

export const getConversations = (params: PageParams & { vehicleId?: string } = {}) =>
  axiosInstance.get<Page<Conversation>>("/assistant/conversations", { params }).then((r) => r.data);

export const getConversation = (id: string) =>
  axiosInstance.get<ConversationDetail>(`/assistant/conversations/${id}`).then((r) => r.data);

export const startConversation = (message: string, vehicleId: string | null) =>
  axiosInstance
    .post<ConversationDetail>("/assistant/conversations", { message, vehicleId })
    .then((r) => r.data);

export const sendMessage = (conversationId: string, message: string) =>
  axiosInstance
    .post<ChatExchange>(`/assistant/conversations/${conversationId}/messages`, { message })
    .then((r) => r.data);

export const deleteConversation = (id: string) => axiosInstance.delete(`/assistant/conversations/${id}`);

export const deleteAllConversations = () =>
  axiosInstance.delete<{ deleted: number }>("/assistant/conversations").then((r) => r.data);

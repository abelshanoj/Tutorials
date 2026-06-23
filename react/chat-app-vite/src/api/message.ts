import { fetchApi } from './client';

export interface MessageValue {
  content?: string;
  created_at?: string;
  id?: string;
  message_type?: string;
  room_id?: string;
  sender_id?: string;
  updated_at?: string;
}

export interface CreateMessageReqDTO {
  content?: string;
  message_type?: string;
}

export const messageApi = {
  async getMessages(roomID: string, params?: {
    page?: number;
    per_page?: number;
    sort_field?: string;
    sort_order?: 'asc' | 'desc';
  }) {
    const query = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined) query.append(key, String(value));
      });
    }
    return fetchApi<MessageValue[]>(`/rooms/${roomID}/messages?${query.toString()}`);
  },

  async sendMessage(roomID: string, data: CreateMessageReqDTO) {
    return fetchApi<MessageValue>(`/chat/rooms/${roomID}/messages`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }
};

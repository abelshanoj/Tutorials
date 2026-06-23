import { fetchApi } from './client';

export interface RoomValue {
  config?: any;
  created_at?: string;
  id?: string;
  last_message_at?: string;
  last_message_id?: string;
  meta?: {
    description?: string;
    name?: string;
  };
  updated_at?: string;
  users?: any[];
}

export interface CreateRoomReqDTO {
  description?: string;
  is_group?: boolean;
  name?: string;
  owner?: string;
  user_ids?: string[];
}

export const roomApi = {
  async createRoom(data: CreateRoomReqDTO) {
    return fetchApi<RoomValue>('/chat/room', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  async getRooms(params?: {
    page?: number;
    per_page?: number;
    sort_field?: string;
    sort_order?: 'asc' | 'desc';
    user_in?: string;
    user_not_in?: string;
  }) {
    const query = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined) query.append(key, String(value));
      });
    }
    return fetchApi<RoomValue[][]>(`/chat/rooms?${query.toString()}`);
  },

  async joinRoom(roomID: string) {
    return fetchApi<RoomValue>(`/chat/room/${roomID}/join`, {
      method: 'POST',
    });
  },

  async leaveRoom(roomID: string) {
    return fetchApi<RoomValue>(`/chat/room/${roomID}/leave`, {
      method: 'POST',
    });
  },

  async sendEvent(roomID: string, event_type: string, userID: string) {
    return fetchApi<any>(`/chat/room/${roomID}/event`, {
      method: 'POST',
      body: JSON.stringify({ event_type, roomID, userID }),
    });
  }
};

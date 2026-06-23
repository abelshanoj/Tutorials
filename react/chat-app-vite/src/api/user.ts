import { fetchApi } from './client';

export interface UserValue {
  created_at?: string;
  email?: string;
  id?: string;
  updated_at?: string;
  username?: string;
}

export const userApi = {
  async getMe() {
    return fetchApi<UserValue>('/user/me');
  }
};

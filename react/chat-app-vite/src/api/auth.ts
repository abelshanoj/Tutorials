import { fetchApi, setAuthToken, removeAuthToken } from './client';

export interface SignInReqDTO {
  login?: string;
  password?: string;
}

export interface SignupReqDTO {
  email?: string;
  password?: string;
  username?: string;
}

export interface JWTResponse {
  access_token?: string;
  expires_in?: number;
  refresh_token?: string;
}

export const authApi = {
  async signin(data: SignInReqDTO) {
    const response = await fetchApi<JWTResponse>('/auth/signin', {
      method: 'POST',
      body: JSON.stringify(data),
    });
    if (response.access_token) {
      setAuthToken(response.access_token);
    }
    return response;
  },

  async signup(data: SignupReqDTO) {
    const response = await fetchApi<JWTResponse>('/auth/signup', {
      method: 'POST',
      body: JSON.stringify(data),
    });
    if (response.access_token) {
      setAuthToken(response.access_token);
    }
    return response;
  },

  logout() {
    removeAuthToken();
  }
};

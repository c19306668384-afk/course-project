// src/services/api.ts
import { MeetingRoom, User, Booking, ApiResponse, VerificationResult, RoomStatus } from '../types';

// 配置后端地址 (Vite 代理会处理 /api 前缀，或者直接写后端全路径)
const BASE_URL = '/api'; 

// 辅助函数：处理 Fetch 请求
async function request<T>(endpoint: string, options: RequestInit = {}): Promise<ApiResponse<T>> {
  const token = localStorage.getItem('token');
  
  const headers = {
    'Content-Type': 'application/json',
    ...(token && { 'Authorization': `Bearer ${token}` }),
    ...options.headers,
  };

  try {
    const response = await fetch(`${BASE_URL}${endpoint}`, {
      ...options,
      headers,
    });

    const data = await response.json();
    return data;
  } catch (error) {
    console.error('API Request Error:', error);
    return { success: false, message: '网络连接异常' };
  }
}

export const api = {
  // --- 认证相关 ---
  
  // 真实账号密码登录
  loginWithCredentials: async (username: string, password: string) => {
    const res = await request<User>('/user/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    if (res.success && res.data) {
      localStorage.setItem('token', res.data.token); // 保存 Token
    }
    return res;
  },

  // --- 新增：注册接口 ---
  register: async (username: string, password: string) => {
    return request('/user/add', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
  },
  
  login: async (role: 'student' | 'admin' | 'device') => {
    let creds = { username: '', password: '' };
    // 这里硬编码一些测试账号，方便你点击按钮直接登录
    if (role === 'admin') creds = { username: 'admin', password: '123' }; // 假设你注册了这个号
    else if (role === 'student') creds = { username: 'student', password: '123' }; // 假设你注册了这个号
    
    // 设备端通常不走普通登录，这里仅作演示
    if (role === 'device') return { success: true, data: { id: 'dev', name: 'Device', role: 'device', token: 'dev_token' } as any };

    return api.loginWithCredentials(creds.username, creds.password);
  },

  // --- 会议室相关 ---
  getRooms: async (token?: string) => {
    return request<MeetingRoom[]>('/rooms');
  },

  // --- 预约相关 ---
  createBooking: async (token: string, bookingData: any) => {
    return request('/booking/create', {
      method: 'POST',
      body: JSON.stringify(bookingData),
    });
  },

  getMyBookings: async (token: string) => {
    // 解析 Token 获取 userId (简单的 Base64 解码，生产环境建议由后端直接通过 Token 识别)
    // 这里为了简单，我们假设后端 /bookings/my 需要 userId 参数，或者后端改写为从 Token 读取
    // 根据你之前的后端代码，我们需要传 userId
    let userId = '';
    try {
      const payload = JSON.parse(atob(token.split('.')[1]));
      userId = payload.id;
    } catch (e) {}

    return request<Booking[]>(`/bookings/my?userId=${userId}`);
  },

  cancelBooking: async (token: string, bookingId: string) => {
    let userId = '';
    try {
        const payload = JSON.parse(atob(token.split('.')[1]));
        userId = payload.id;
    } catch (e) {}

    return request('/booking/cancel', {
      method: 'POST',
      body: JSON.stringify({ bookingId, userId }),
    });
  },

  // --- 人脸识别相关 ---
 uploadFace: async (token: string, images: string[]) => {
    let userId = '';
    try {
        const payload = JSON.parse(atob(token.split('.')[1]));
        userId = payload.id;
    } catch (e) {}

    return request('/upload', {
      method: 'POST',
      // 发送 images 数组
      body: JSON.stringify({ userId, images: images }),
    });
  },

  verifyFaceAccess: async (deviceId: string, roomId: string, imageBase64: string) => {
    const rawResponse = await request<any>('/verify', {
      method: 'POST',
      body: JSON.stringify({ roomId, image: imageBase64 }),
    });
    
    // --- 关键修改：强制转为 any 类型 ---
    // 这样 TypeScript 就不会检查 res 上有没有 status 属性了
    const res = rawResponse as any;

    return {
      // 现在可以随意读取 status, access, username 了
      success: res.status === 'success', 
      data: {
        allowed: res.access === 'granted',
        message: res.message,
        userName: res.username
      } as VerificationResult
    };
  },


  // --- 管理员相关 ---
  admin: {
    getPendingUsers: () => request<User[]>('/admin/pending-users'),
    getAllUsers: () => request<User[]>('/admin/all-users'),
    getAllBookings: () => request<Booking[]>('/admin/all-bookings'),
    approveUser: (userId: string, approve: boolean) => request('/admin/approve-user', {
        method: 'POST',
        body: JSON.stringify({ userId, approve })
    }),
    updateBookingStatus: (bookingId: string, status: 'CONFIRMED' | 'CANCELLED') => request('/admin/update-booking-status', {
        method: 'POST',
        body: JSON.stringify({ bookingId, status })
    })
  }
};
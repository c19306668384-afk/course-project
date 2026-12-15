export enum RoomStatus {
  AVAILABLE = 'AVAILABLE', // 空闲
  OCCUPIED = 'OCCUPIED',   // 占用 (当前正在使用)
  RESERVED = 'RESERVED'    // 已预约 (未来有时段)
}

export interface Equipment {
  id: string;
  name: string;
  icon: string; // Icon name
}

export interface MeetingRoom {
  id: string;
  name: string;
  location: string;
  capacity: number;
  equipment: string[];
  status: RoomStatus;
  openTime: string; // e.g., "08:00"
  closeTime: string; // e.g., "22:00"
  imageUrl: string;
}

export type UserRole = 'student' | 'teacher' | 'admin';

export interface User {
  id: string;
  name: string;
  role: UserRole;
  department?: string; // e.g., 计算机学院
  hasFaceRegistered: boolean;
  isApproved: boolean; // For admin approval flow
  token: string;
  faceFeature?: string; // Simulated encrypted feature
  violationCount?: number; // Number of violations
}

export interface Booking {
  id: string;
  userId: string;
  roomId: string;
  roomName: string;
  date: string;
  startTime: string;
  endTime: string;
  purpose: string;
  status: 'PENDING' | 'CONFIRMED' | 'COMPLETED' | 'CANCELLED'| 'CHECKED_IN';
  timestamp: number;
}

export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  message?: string;
}

// --- New Types for Door Control & Admin ---

export interface VerificationResult {
  allowed: boolean;
  message: string;
  userName?: string;
  doorSignal?: boolean; // Signal to hardware
}

export interface FaceRegistrationRequest {
  userId: string;
  imageBase64: string;
}

export interface RoomOperationLog {
  id: string;
  operatorId: string;
  action: 'CREATE' | 'UPDATE' | 'DELETE';
  timestamp: number;
  details: string;
}
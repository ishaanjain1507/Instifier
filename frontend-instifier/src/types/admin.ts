// Shared types for admin components
export interface User {
  _id: string;
  email: string;
  username?: string;
  is_admin?: boolean;
  is_banned?: boolean;
  created_at?: string;
  last_login?: string;
}

export interface Creator {
  _id: string;
  username: string;
  follower_count?: number;
  price_2_story?: number;
  price_reel_story?: number;
  profile_pic_url?: string;
  bio?: string;
  is_active?: boolean;
  created_at?: string;
}

export interface Order {
  _id: string;
  user_id: string;
  total_price: number;
  items: OrderItem[];
  status?: 'pending' | 'confirmed' | 'in_progress' | 'completed' | 'cancelled';
  created_at?: string;
  updated_at?: string;
  notes?: string;
}

export interface OrderItem {
  creator_id: string;
  option: string;
  username?: string;
  price?: number;
}

export interface CartItem {
  creator_id: string;
  option: 'shortlist' | '2story' | 'reel+story';
  username?: string;
  added_at?: string;
}

export interface UserCart {
  _id: string;
  user_id: string;
  items: CartItem[];
  updated_at?: string;
}

export interface ConfirmModalState {
  isOpen: boolean;
  type: string;
  target: any;
  requiredText?: string;
}

export interface AdminStats {
  total_users: number;
  total_creators: number;
  total_orders: number;
  total_revenue: number;
  active_users: number;
  pending_orders: number;
}

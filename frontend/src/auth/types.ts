import type { Session, SupabaseClient } from '@supabase/supabase-js'

export interface AuthConfig {
  enabled: boolean
  supabase_url?: string
  publishable_key?: string
}
export interface AccountProfile {
  user_id: string
  email: string
  display_name: string
  avatar_color: string
  status: 'PENDING' | 'APPROVED' | 'BLOCKED'
  role: 'ADMIN' | 'PLAYER'
  player_id: string | null
  created_at: string
}
export interface AdminUser {
  user_id: string
  display_name: string
  status: string
  role: string
}
export interface PlayerOption {
  id: string
  display_name: string
}
export interface LinkRequest {
  id: string
  user_id: string
  player_id: string
  status: string
}
export interface AuthState {
  client: SupabaseClient | null
  session: Session | null
  initializing: boolean
  configError: string | null
  recovery: boolean
  setRecovery: (value: boolean) => void
  logout: () => Promise<string | null>
}

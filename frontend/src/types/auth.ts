export type UserType = "staff" | "customer";

export interface UserBranchAccess {
  branch_id: string;
  branch_code: string;
  access_level: "manager" | "member" | "viewer";
  is_default: boolean;
  assigned_at?: string;
}

export interface AuthUser {
  id: string;
  public_id: string;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  phone: string;
  user_type: UserType;
  organization_id: string;
  default_branch_id: string;
  role_codes: string[];
  direct_permissions: string[];
  effective_permissions: string[];
  branch_access: UserBranchAccess[];
  is_active: boolean;
  is_staff: boolean;
  last_login: string | null;
  created_at: string;
  updated_at: string;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface AuthTokenResponse {
  access: string;
  refresh: string;
  user: AuthUser;
}

export interface Address {
  line1: string;
  line2: string;
  city: string;
  state: string;
  postal_code: string;
  country: string;
}

export interface TaxRegistration {
  gstin: string;
  pan: string;
  legal_name: string;
  state_code: string;
}

export interface Organization {
  id: string;
  code: string;
  name: string;
  legal_name: string;
  email: string;
  phone: string;
  website: string;
  base_currency: string;
  timezone: string;
  address?: Address;
  tax_registration?: TaxRegistration;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface BranchCapabilities {
  has_print_farm: boolean;
  has_warehouse: boolean;
  has_retail_counter: boolean;
  supports_dispatch: boolean;
}

export interface Branch {
  id: string;
  organization_id: string;
  code: string;
  name: string;
  branch_type: "hq" | "factory" | "warehouse" | "retail" | "hybrid";
  status: "active" | "inactive" | "maintenance";
  email: string;
  phone: string;
  address?: Address;
  capabilities?: BranchCapabilities;
  is_default: boolean;
  created_at: string;
  updated_at: string;
}

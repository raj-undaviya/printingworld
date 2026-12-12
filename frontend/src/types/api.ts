export interface ApiErrorDetail {
  code: string;
  message: string;
  details?: unknown;
  status_code: number;
}

export interface ApiErrorEnvelope {
  success: false;
  error: ApiErrorDetail;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface HealthResponse {
  status: "ok" | "degraded";
  api_version: string;
  database: {
    connected: boolean;
    database_name: string;
    is_replica_set: boolean;
    replica_set_name: string | null;
    server_version: string | null;
    host_summary: string;
    error: string | null;
  };
}

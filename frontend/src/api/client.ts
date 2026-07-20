import type { RegionInfo, ResourceGroupInfo, RunDetail, RunSummary, SubscriptionInfo } from '../types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

export interface ApiSession {
  appToken: string;
}

async function request<T>(path: string, session?: ApiSession, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  headers.set('Content-Type', headers.get('Content-Type') || 'application/json');
  if (session?.appToken) headers.set('Authorization', `Bearer ${session.appToken}`);
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || response.statusText);
  }
  return response.json() as Promise<T>;
}

export async function login(username: string, password: string) {
  return request<{ token: string; username: string }>('/api/auth/login', undefined, {
    method: 'POST',
    body: JSON.stringify({ username, password })
  });
}

export async function listSubscriptions(session: ApiSession) {
  return request<{ subscriptions: SubscriptionInfo[] }>('/api/azure/subscriptions', session);
}

export async function listResourceGroups(session: ApiSession, subscriptionId: string) {
  return request<{ resourceGroups: ResourceGroupInfo[] }>(`/api/azure/subscriptions/${subscriptionId}/resource-groups`, session);
}

export async function listRegions(session: ApiSession, subscriptionId: string) {
  return request<{ regions: RegionInfo[] }>(`/api/azure/subscriptions/${subscriptionId}/regions`, session);
}

export async function createRun(session: ApiSession, payload: {
  run_name: string;
  tenant_id: string;
  subscription_id: string;
  resource_groups: string[];
  target_regions: string[];
  scenarios: string[];
  recommend_best_region?: boolean;
  candidate_regions?: string[];
}) {
  return request<RunDetail>('/api/runs', session, { method: 'POST', body: JSON.stringify(payload) });
}

export async function listRuns(session: ApiSession) {
  return request<{ runs: RunSummary[] }>('/api/runs', session);
}

export async function getRun(session: ApiSession, id: string) {
  return request<RunDetail>(`/api/runs/${id}`, session);
}

export async function deleteRun(session: ApiSession, id: string) {
  const response = await fetch(`${API_BASE}/api/runs/${id}`, { method: 'DELETE', headers: { Authorization: `Bearer ${session.appToken}` } });
  if (!response.ok) throw new Error(await response.text());
}

export function exportUrl(id: string, format: 'csv' | 'json' | 'markdown', appToken: string) {
  return `${API_BASE}/api/runs/${id}/export/${format}?app_token=${encodeURIComponent(appToken)}`;
}

export type RunStatus = 'queued' | 'running' | 'completed' | 'failed' | 'cancelled';

export interface SubscriptionInfo {
  subscription_id: string;
  display_name: string;
  state?: string;
}

export interface ResourceGroupInfo {
  name: string;
  location?: string;
}

export interface RegionInfo {
  name: string;
  display_name: string;
}

export interface AlternateRegionRanking {
  region: string;
  score: number;
  strong_fit: boolean;
  blockers: number;
  quota_issues: number;
  zone_issues: number;
  manual_validations: number;
  good_candidates: number;
  matched_scenarios: string[];
}

export interface AlternateRegionRecommendation {
  scenario?: string;
  recommended_region: string;
  recommended_region_reason: string;
  recommended_region_scenarios: string[];
  selected_regions_fit: boolean;
  rankings: AlternateRegionRanking[];
  scenario_recommendations?: AlternateRegionRecommendation[];
}

export interface ComputeFleetProfile {
  resource_name?: string;
  resource_group?: string;
  scenario?: string;
  target_region?: string;
  readiness?: string;
  recommended_strategy?: string;
  candidate_vm_sizes?: string[];
  zone_policy?: string;
  quota_risk?: string;
  zone_risk?: string;
  blockers?: string[];
  notes?: string;
}

export interface ComputeFleetAdvisory {
  advisory_only?: boolean;
  does_not_deploy_or_reserve_capacity?: boolean;
  does_not_call_azure_write_apis?: boolean;
  scope?: string;
  recommended_primary_strategy?: string;
  secondary_strategies?: string[];
  alternate_region?: string | null;
  summary?: {
    vm_findings?: number;
    ready?: number;
    best_effort?: number;
    manual_validation_needed?: number;
    blocked?: number;
  };
  profiles?: ComputeFleetProfile[];
  example_bicep_label?: string;
  example_bicep?: string;
}

export interface ReportMetadata {
  formats?: string[];
  generated_from?: string;
  recommend_best_region?: boolean;
  alternate_region_recommendation?: AlternateRegionRecommendation | null;
  compute_fleet_advisory?: ComputeFleetAdvisory;
  [key: string]: unknown;
}

export interface RunSummary {
  id: string;
  run_name: string;
  created_at: string;
  tenant_id: string;
  subscription_id: string;
  selected_resource_groups: string[];
  selected_regions: string[];
  selected_scenarios: string[];
  status: RunStatus;
  blockers_count: number;
  warnings_count: number;
  manual_validation_count: number;
}

export interface RunDetail extends RunSummary {
  started_at?: string;
  completed_at?: string;
  source_inventory: { count?: number; resources?: unknown[]; by_type?: Record<string, number> };
  findings: Record<string, string>[];
  region_summary: Record<string, string>[];
  errors: string[];
  warnings: string[];
  report_metadata: ReportMetadata;
  progress_message: string;
}

export interface AssessmentDraft {
  sourceRunId?: string;
  tenant_id: string;
  subscription_id: string;
  resource_groups: string[];
  target_regions: string[];
  scenarios: string[];
  recommend_best_region?: boolean;
}

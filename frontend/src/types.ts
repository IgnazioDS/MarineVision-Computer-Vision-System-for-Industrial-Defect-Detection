export type Severity = 'critical' | 'high' | 'medium' | 'low';
export type InspectionStatus = 'pending' | 'processing' | 'completed' | 'failed';
export type SourceType = 'image' | 'video';
export type MediaKind = 'original' | 'annotated' | 'frame' | 'frame_annotated';
export type ReportFormat = 'html' | 'pdf' | 'json';
export type DefectClass =
  | 'corrosion'
  | 'crack'
  | 'leak'
  | 'missing_bolt'
  | 'damaged_component'
  | 'cable_disorder'
  | 'safety_hazard'
  | 'surface_wear';

export type AssetType =
  | 'vessel'
  | 'crane'
  | 'pipeline'
  | 'engine'
  | 'pump'
  | 'generator'
  | 'electrical_panel'
  | 'hull'
  | 'deck_equipment'
  | 'other';

export interface Asset {
  id: string;
  name: string;
  asset_type: AssetType;
  location: string;
  description: string;
  external_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface AssetCreate {
  name: string;
  asset_type?: AssetType;
  location?: string;
  description?: string;
  external_id?: string | null;
}

export interface AssetUpdate {
  name?: string;
  asset_type?: AssetType;
  location?: string;
  description?: string;
  external_id?: string | null;
}

export interface Inspection {
  id: string;
  asset_id: string;
  asset?: Asset | null;
  title: string;
  notes: string;
  status: InspectionStatus;
  source_type: SourceType;
  detector_backend: string;
  external_ref: string | null;
  error_message: string;
  summary: InspectionSummary | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

export interface InspectionSummary {
  total: number;
  by_severity: Record<Severity, number>;
  by_class: Record<string, number>;
  max_severity: Severity | null;
  frames_processed: number;
  backend: string;
}

export interface Detection {
  id: string;
  inspection_id: string;
  media_id: string;
  defect_class: DefectClass;
  confidence: number;
  severity: Severity;
  bbox_x: number;
  bbox_y: number;
  bbox_w: number;
  bbox_h: number;
  area_ratio: number;
  details: Record<string, unknown>;
  created_at: string;
}

export interface Media {
  id: string;
  inspection_id: string;
  kind: MediaKind;
  frame_index: number | null;
  width: number;
  height: number;
  created_at: string;
}

export interface InspectionDetail extends Inspection {
  detections: Detection[];
  media: Media[];
}

export interface Report {
  id: string;
  inspection_id: string;
  format: ReportFormat;
  created_at: string;
}

export interface StatsOverviewDetectionBySeverity {
  critical: number;
  high: number;
  medium: number;
  low: number;
}

export interface StatsOverviewByStatus {
  pending: number;
  processing: number;
  completed: number;
  failed: number;
}

export interface StatsOverviewPerDay {
  date: string;
  count: number;
}

export interface StatsOverviewTopAsset {
  asset_id: string;
  asset_name: string;
  detections: number;
  critical: number;
}

export interface StatsOverview {
  assets_total: number;
  inspections_total: number;
  detections_total: number;
  inspections_by_status: StatsOverviewByStatus;
  detections_by_severity: StatsOverviewDetectionBySeverity;
  detections_by_class: Record<string, number>;
  inspections_per_day: StatsOverviewPerDay[];
  top_assets: StatsOverviewTopAsset[];
}

export interface ApiResponse<T> {
  success: boolean;
  data: T | null;
  error: string | null;
  meta: {
    total?: number;
    page?: number;
    page_size?: number;
  } | null;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

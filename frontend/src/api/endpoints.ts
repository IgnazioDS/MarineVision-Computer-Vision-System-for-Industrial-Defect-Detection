import { request } from './client';
import {
  Asset,
  AssetCreate,
  AssetUpdate,
  Inspection,
  InspectionDetail,
  Detection,
  Media,
  Report,
  StatsOverview,
  Severity,
  InspectionStatus,
  AssetType,
  ReportFormat,
} from '../types';

// Assets
export async function listAssets(
  page: number = 1,
  pageSize: number = 20,
  assetType?: AssetType,
  search?: string,
): Promise<{ data: Asset[]; meta: { total: number; page: number; page_size: number } | null }> {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  if (assetType) params.append('asset_type', assetType);
  if (search) params.append('search', search);

  const result = await request<Asset[]>(`/api/v1/assets?${params}`);
  return result as { data: Asset[]; meta: { total: number; page: number; page_size: number } | null };
}

export async function createAsset(data: AssetCreate): Promise<{ data: Asset; meta: Record<string, unknown> | null }> {
  return request<Asset>('/api/v1/assets', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
}

export async function getAsset(id: string): Promise<{ data: Asset; meta: Record<string, unknown> | null }> {
  return request<Asset>(`/api/v1/assets/${id}`);
}

export async function updateAsset(
  id: string,
  data: AssetUpdate,
): Promise<{ data: Asset; meta: Record<string, unknown> | null }> {
  return request<Asset>(`/api/v1/assets/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
}

export async function deleteAsset(id: string): Promise<{ data: { deleted: boolean }; meta: Record<string, unknown> | null }> {
  return request<{ deleted: boolean }>(`/api/v1/assets/${id}`, {
    method: 'DELETE',
  });
}

// Inspections
export interface InspectionFilters {
  page?: number;
  pageSize?: number;
  assetId?: string;
  status?: InspectionStatus;
  severity?: Severity;
  dateFrom?: string;
  dateTo?: string;
}

export async function listInspections(
  filters: InspectionFilters,
): Promise<{ data: Inspection[]; meta: { total: number; page: number; page_size: number } | null }> {
  const params = new URLSearchParams({
    page: String(filters.page ?? 1),
    page_size: String(filters.pageSize ?? 20),
  });
  if (filters.assetId) params.append('asset_id', filters.assetId);
  if (filters.status) params.append('status', filters.status);
  if (filters.severity) params.append('severity', filters.severity);
  if (filters.dateFrom) params.append('date_from', filters.dateFrom);
  if (filters.dateTo) params.append('date_to', filters.dateTo);

  const result = await request<Inspection[]>(`/api/v1/inspections?${params}`);
  return result as { data: Inspection[]; meta: { total: number; page: number; page_size: number } | null };
}

export async function getInspection(id: string): Promise<{ data: InspectionDetail; meta: Record<string, unknown> | null }> {
  return request<InspectionDetail>(`/api/v1/inspections/${id}`);
}

export async function createInspection(
  formData: FormData,
): Promise<{ data: Inspection; meta: Record<string, unknown> | null }> {
  return request<Inspection>('/api/v1/inspections', {
    method: 'POST',
    body: formData,
  });
}

export async function deleteInspection(id: string): Promise<{ data: { deleted: boolean }; meta: Record<string, unknown> | null }> {
  return request<{ deleted: boolean }>(`/api/v1/inspections/${id}`, {
    method: 'DELETE',
  });
}

// Detections
export async function listDetections(
  inspectionId: string,
  severity?: Severity,
): Promise<{ data: Detection[]; meta: Record<string, unknown> | null }> {
  const params = new URLSearchParams();
  if (severity) params.append('severity', severity);

  const query = params.toString();
  const url = query ? `/api/v1/inspections/${inspectionId}/detections?${query}` : `/api/v1/inspections/${inspectionId}/detections`;

  return request<Detection[]>(url);
}

// Media
export function mediaFileUrl(id: string): string {
  return `/api/v1/media/${id}/file`;
}

// Reports
export async function createReport(
  inspectionId: string,
  format: ReportFormat,
): Promise<{ data: Report; meta: Record<string, unknown> | null }> {
  return request<Report>(`/api/v1/inspections/${inspectionId}/reports`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ format }),
  });
}

export async function listReports(
  page: number = 1,
  pageSize: number = 20,
  inspectionId?: string,
): Promise<{ data: Report[]; meta: { total: number; page: number; page_size: number } | null }> {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  if (inspectionId) params.append('inspection_id', inspectionId);

  const result = await request<Report[]>(`/api/v1/reports?${params}`);
  return result as { data: Report[]; meta: { total: number; page: number; page_size: number } | null };
}

export function reportFileUrl(id: string): string {
  return `/api/v1/reports/${id}/file`;
}

// Stats
export async function getStats(): Promise<{ data: StatsOverview; meta: Record<string, unknown> | null }> {
  return request<StatsOverview>('/api/v1/stats/overview');
}

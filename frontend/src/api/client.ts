import { ApiResponse, ApiError } from '../types';

interface RequestOptions extends RequestInit {
  timeout?: number;
}

export async function request<T>(
  path: string,
  init?: RequestOptions,
): Promise<{ data: T; meta: Record<string, unknown> | null }> {
  const url = new URL(path, window.location.origin);
  const timeoutMs = init?.timeout ?? 30000;

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, {
      ...init,
      signal: controller.signal,
    });

    clearTimeout(timeoutId);

    if (!response.ok && response.status !== 422) {
      // Handle non-JSON error responses
      const contentType = response.headers.get('content-type');
      let errorMessage = `HTTP ${response.status}`;

      if (contentType?.includes('application/json')) {
        try {
          const json: ApiResponse<unknown> = await response.json();
          if (!json.success && json.error) {
            errorMessage = json.error;
          }
        } catch {
          // JSON parse failed, use default message
        }
      }

      throw new ApiError(errorMessage, response.status);
    }

    const json: ApiResponse<T> = await response.json();

    if (!json.success) {
      throw new ApiError(json.error || 'Unknown error', response.status);
    }

    if (json.data === null && response.status !== 204) {
      throw new ApiError('No data in response', response.status);
    }

    return {
      data: json.data as T,
      meta: json.meta,
    };
  } catch (error) {
    clearTimeout(timeoutId);

    if (error instanceof ApiError) {
      throw error;
    }

    if (error instanceof TypeError && error.message.includes('Failed to fetch')) {
      throw new ApiError('Network error: unable to reach server', 0);
    }

    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new ApiError('Request timeout', 408);
    }

    throw new ApiError(
      error instanceof Error ? error.message : 'Unknown error',
      0,
    );
  }
}

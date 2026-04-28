import axios, { AxiosInstance, AxiosError } from 'axios';
import type { Shipment, AgentStatus, ApprovalRequest } from '../types';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string) || 'http://localhost:8000';
const API_TIMEOUT = 30000; // 30 seconds

class ApiService {
  private static instance: ApiService;
  private client: AxiosInstance;

  private constructor() {
    this.client = axios.create({
      baseURL: `${API_BASE_URL}/api/v1`,
      timeout: API_TIMEOUT,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor for logging
    this.client.interceptors.request.use(
      (config) => {
        console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`);
        return config;
      },
      (error) => {
        console.error('[API Request Error]', error);
        return Promise.reject(error);
      }
    );

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => {
        console.log(`[API] Response: ${response.status}`);
        return response;
      },
      (error: AxiosError) => {
        const message = (error.response?.data as Record<string, unknown>)?.message || error.message;
        console.error(`[API Error] ${error.status}: ${message}`);
        return Promise.reject(error);
      }
    );
  }

  static getInstance(): ApiService {
    if (!ApiService.instance) {
      ApiService.instance = new ApiService();
    }
    return ApiService.instance;
  }

  async fetchActiveShipments(retries = 3): Promise<Shipment[]> {
    try {
      const response = await this.client.get<Shipment[]>('/agents/status');
      return response.data;
    } catch (error) {
      if (retries > 0 && this.isRetryable(error)) {
        await this.delay(1000);
        return this.fetchActiveShipments(retries - 1);
      }
      throw this.handleError(error);
    }
  }

  async fetchAgentStatuses(retries = 3): Promise<AgentStatus[]> {
    try {
      const response = await this.client.get<AgentStatus[]>('/agents/status');
      return response.data;
    } catch (error) {
      if (retries > 0 && this.isRetryable(error)) {
        await this.delay(1000);
        return this.fetchAgentStatuses(retries - 1);
      }
      throw this.handleError(error);
    }
  }

  async fetchPendingApprovals(retries = 3): Promise<ApprovalRequest[]> {
    try {
      const response = await this.client.get<ApprovalRequest[]>('/approval/pending');
      return response.data;
    } catch (error) {
      if (retries > 0 && this.isRetryable(error)) {
        await this.delay(1000);
        return this.fetchPendingApprovals(retries - 1);
      }
      throw this.handleError(error);
    }
  }

  async fetchApprovalDetails(id: string): Promise<ApprovalRequest> {
    try {
      const response = await this.client.get<ApprovalRequest>(`/approval/${id}`);
      return response.data;
    } catch (error) {
      throw this.handleError(error);
    }
  }

  async submitApprovalDecision(
    id: string,
    approved: boolean,
    notes?: string
  ): Promise<{ status: string; message: string }> {
    try {
      const endpoint = approved ? `/approval/approve/${id}` : `/approval/reject/${id}`;
      const response = await this.client.post(endpoint, notes ? { notes } : {});
      return response.data;
    } catch (error) {
      throw this.handleError(error);
    }
  }

  async orchestrateDeliveryWorkflow(data: Record<string, unknown>): Promise<unknown> {
    try {
      const response = await this.client.post('/agents/orchestrate/delivery', data);
      return response.data;
    } catch (error) {
      throw this.handleError(error);
    }
  }

  async simulateAgentThinking(delayMs: number = 2000): Promise<void> {
    return this.delay(delayMs);
  }

  private isRetryable(error: unknown): boolean {
    if (!axios.isAxiosError(error)) return false;
    const status = error.response?.status;
    return status === 408 || status === 429 || status === 503 || !error.response;
  }

  private delay(ms: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  private handleError(error: unknown): Error {
    if (axios.isAxiosError(error)) {
      if (!error.response) {
        return new Error('Network error: Unable to connect to server');
      }
      const message = (error.response.data as Record<string, unknown>)?.message || error.message;
      return new Error(`API Error: ${message}`);
    }
    return error instanceof Error ? error : new Error('Unknown error occurred');
  }
}

export default ApiService.getInstance();

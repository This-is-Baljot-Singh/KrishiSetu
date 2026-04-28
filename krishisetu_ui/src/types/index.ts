/// Type definitions for KrishiSetu API responses

export type ShipmentStatus = 
  | 'PENDING'
  | 'IN_TRANSIT'
  | 'QUALITY_CHECK'
  | 'PRICING_ANALYSIS'
  | 'APPROVED'
  | 'COMPLETED'
  | 'DELAYED';

export interface Shipment {
  id: string;
  batch_id: string;
  product_type: string;
  quantity: number;
  origin: string;
  destination: string;
  status: ShipmentStatus;
  quality_score: number;
  cost_increase_percent: number;
  estimated_delivery: string;
  last_updated: string;
  optimal_route: string;
}

export type AgentType = 'ORCHESTRATOR' | 'LOGISTICS' | 'QUALITY' | 'ECONOMIC';
export type AgentOperationStatus = 'IDLE' | 'THINKING' | 'PROCESSING' | 'WAITING_FOR_APPROVAL';

export interface AgentStatus {
  type: AgentType;
  name: string;
  status: AgentOperationStatus;
  last_activity: string;
  current_task: string;
  progress_percent: number;
  model_name: string;
}

export type AlertType = 'COST_INCREASE' | 'HEAT_CORRIDOR' | 'QUALITY_DROP' | 'DELAY' | 'CUSTOM' | 'APPROVAL';
export type AlertSeverity = 'INFO' | 'WARNING' | 'CRITICAL';

export interface Alert {
  id: string;
  shipment_id: string;
  type: AlertType;
  severity: AlertSeverity;
  title: string;
  message: string;
  timestamp: string;
  is_read: boolean;
  requires_action: boolean;
  action_required?: string;
  metadata?: Record<string, unknown>;
}

export type ApprovalReason = 'COST_INCREASE' | 'ROUTE_CHANGE' | 'QUALITY_ISSUE' | 'DELAY_MITIGATION';

export interface ApprovalRequest {
  id: string;
  shipment_id: string;
  reason: ApprovalReason;
  current_cost: number;
  proposed_cost: number;
  cost_increase_percent: number;
  current_route: string;
  proposed_route: string;
  timestamp: string;
  expires_at: string;
}

export interface ApiError {
  message: string;
  code?: string;
  timestamp?: string;
}

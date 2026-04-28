import { formatDistanceToNow } from 'date-fns';

export function formatTimeAgo(timestamp: string): string {
  try {
    const date = new Date(timestamp);
    const now = new Date();
    const diffSeconds = (now.getTime() - date.getTime()) / 1000;

    if (diffSeconds < 60) {
      return 'just now';
    } else if (diffSeconds < 3600) {
      const minutes = Math.floor(diffSeconds / 60);
      return `${minutes}m ago`;
    } else if (diffSeconds < 86400) {
      const hours = Math.floor(diffSeconds / 3600);
      return `${hours}h ago`;
    }
    return formatDistanceToNow(date, { addSuffix: true });
  } catch {
    return 'unknown time';
  }
}

export function formatCurrency(value: number): string {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2,
  }).format(value);
}

export function formatPercentage(value: number): string {
  return `${value.toFixed(2)}%`;
}

export function getStatusColor(status: string): string {
  const colors: Record<string, string> = {
    PENDING: '#6B7280',
    IN_TRANSIT: '#3B82F6',
    QUALITY_CHECK: '#F59E0B',
    PRICING_ANALYSIS: '#A855F7',
    APPROVED: '#10B981',
    COMPLETED: '#10B981',
    DELAYED: '#EF4444',
    IDLE: '#6B7280',
    THINKING: '#F59E0B',
    PROCESSING: '#3B82F6',
    WAITING_FOR_APPROVAL: '#EF4444',
  };
  return colors[status] || '#6B7280';
}

export function getStatusIcon(status: string): string {
  const icons: Record<string, string> = {
    PENDING: '⏳',
    IN_TRANSIT: '🚚',
    QUALITY_CHECK: '🔍',
    PRICING_ANALYSIS: '💰',
    APPROVED: '✅',
    COMPLETED: '✓',
    DELAYED: '⚠️',
    IDLE: '😴',
    THINKING: '🤔',
    PROCESSING: '⚙️',
    WAITING_FOR_APPROVAL: '👤',
  };
  return icons[status] || '📌';
}

export function getSeverityColor(severity: string): {
  bg: string;
  border: string;
  text: string;
} {
  const colors: Record<string, { bg: string; border: string; text: string }> = {
    CRITICAL: {
      bg: '#FEE2E2',
      border: '#FECACA',
      text: '#DC2626',
    },
    WARNING: {
      bg: '#FEF3C7',
      border: '#FDE68A',
      text: '#D97706',
    },
    INFO: {
      bg: '#DBEAFE',
      border: '#BFDBFE',
      text: '#2563EB',
    },
  };
  return colors[severity] || colors.INFO;
}

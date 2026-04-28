import type { Shipment } from '../types';
import styles from './ActiveShipments.module.css';

interface Props {
  shipments: Shipment[];
  isLoading: boolean;
  onRefresh: () => void;
}

export default function ActiveShipments({ shipments, isLoading, onRefresh }: Props) {
  const getStatusClass = (status: string) => {
    const statusMap: Record<string, string> = {
      PENDING: styles['status-pending'],
      IN_TRANSIT: styles['status-in-transit'],
      QUALITY_CHECK: styles['status-quality-check'],
      PRICING_ANALYSIS: styles['status-pricing-analysis'],
      APPROVED: styles['status-approved'],
      COMPLETED: styles['status-completed'],
      DELAYED: styles['status-delayed'],
    };
    return statusMap[status] || styles['status-pending'];
  };

  const getProductIcon = (productType: string) => {
    const icons: Record<string, string> = {
      tomatoes: '🍅',
      peppers: '🌶️',
      onions: '🧅',
      potatoes: '🥔',
      carrots: '🥕',
      lettuce: '🥬',
      spinach: '🥬',
      default: '🌾',
    };
    return icons[productType.toLowerCase()] || icons.default;
  };

  return (
    <div className={styles['active-shipments-section']}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <span style={{ fontSize: '18px', fontWeight: 600, color: 'var(--text-primary)' }}>
            🚚 Active Shipments
          </span>
          <div style={{
            display: 'inline-flex',
            alignItems: 'center',
            justifyContent: 'center',
            minWidth: '32px',
            height: '24px',
            padding: '0 8px',
            backgroundColor: '#DBEAFE',
            color: '#0284C7',
            borderRadius: '12px',
            fontSize: '11px',
            fontWeight: 600,
          }}>
            {shipments.length}
          </div>
        </div>
        <button
          onClick={onRefresh}
          disabled={isLoading}
          style={{
            background: 'none',
            border: 'none',
            cursor: isLoading ? 'not-allowed' : 'pointer',
            opacity: isLoading ? 0.6 : 1,
            fontSize: '18px',
          }}
        >
          🔄
        </button>
      </div>

      {shipments.length === 0 ? (
        <div className={styles['empty-state']}>
          <div className={styles['empty-state-icon']}>🚚</div>
          <div className={styles['empty-state-text']}>No active shipments</div>
        </div>
      ) : (
        <div className={styles['shipments-list']}>
          {shipments.map((shipment) => (
            <div key={shipment.id} className={styles['shipment-card']}>
              <div className={styles['shipment-header']}>
                <div className={styles['shipment-id']}>ID: {shipment.id}</div>
                <div className={`${styles['shipment-status-badge']} ${getStatusClass(shipment.status)}`}>
                  <span>📌</span>
                  <span>{shipment.status}</span>
                </div>
              </div>

              <div className={styles['shipment-product']}>
                <div className={styles['product-icon']}>{getProductIcon(shipment.product_type)}</div>
                <div className={styles['product-info']}>
                  <div className={styles['product-name']}>{shipment.product_type}</div>
                  <div className={styles['product-quantity']}>Qty: {shipment.quantity} kg</div>
                </div>
                {shipment.cost_increase_percent > 0 && (
                  <div style={{ marginLeft: 'auto' }}>
                    <div className={styles['cost-increase-badge']}>
                      ↑ {shipment.cost_increase_percent.toFixed(2)}%
                    </div>
                  </div>
                )}
              </div>

              <div className={styles['shipment-details']}>
                <div className={styles['detail-item']}>
                  <div className={styles['detail-label']}>From</div>
                  <div className={styles['detail-value']}>{shipment.origin}</div>
                </div>
                <div className={styles['detail-item']}>
                  <div className={styles['detail-label']}>To</div>
                  <div className={styles['detail-value']}>{shipment.destination}</div>
                </div>
                <div className={styles['detail-item']}>
                  <div className={styles['detail-label']}>Est. Delivery</div>
                  <div className={styles['detail-value']}>{formatDeliveryTime(shipment.estimated_delivery)}</div>
                </div>
                <div className={styles['detail-item']}>
                  <div className={styles['detail-label']}>Quality</div>
                  <div className={styles['quality-score-container']}>
                    <div className={styles['detail-value']}>{shipment.quality_score}/100</div>
                    <div className={styles['quality-score-bar']}>
                      <div
                        className={styles['quality-score-fill']}
                        style={{ width: `${(shipment.quality_score / 100) * 100}%` }}
                      />
                    </div>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function formatDeliveryTime(timestamp: string): string {
  try {
    const date = new Date(timestamp);
    const now = new Date();
    const isToday = date.toDateString() === now.toDateString();
    
    if (isToday) {
      return `Today, ${date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}`;
    }
    return date.toLocaleDateString();
  } catch {
    return 'Unknown';
  }
}

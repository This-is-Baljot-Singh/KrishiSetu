import { useState } from 'react';
import type { Alert } from '../types';
import styles from './Alerts.module.css';

interface Props {
  alerts: Alert[];
  isLoading: boolean;
  onRefresh: () => void;
}

export default function Alerts({ alerts, isLoading, onRefresh }: Props) {
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null);

  const criticalCount = alerts.filter((a) => a.severity === 'CRITICAL').length;
  const warningCount = alerts.filter((a) => a.severity === 'WARNING').length;
  const infoCount = alerts.filter((a) => a.severity === 'INFO').length;
  const unreadCount = alerts.filter((a) => !a.is_read).length;

  const getAlertClass = (severity: string) => {
    const severityMap: Record<string, string> = {
      CRITICAL: styles['alert-critical'],
      WARNING: styles['alert-warning'],
      INFO: styles['alert-info'],
    };
    return severityMap[severity] || styles['alert-info'];
  };

  const getTypeEmoji = (type: string) => {
    const emojiMap: Record<string, string> = {
      TEMPERATURE: '🌡️',
      DELAY: '⏰',
      QUALITY: '✓',
      COST_INCREASE: '💰',
      HEAT_CORRIDOR: '🔥',
      QUALITY_DROP: '📉',
      SYSTEM: '⚙️',
      APPROVAL: '👤',
      CUSTOM: '📢',
    };
    return emojiMap[type] || '📢';
  };

  const getSeverityEmoji = (severity: string) => {
    const emojiMap: Record<string, string> = {
      CRITICAL: '🔴',
      WARNING: '🟡',
      INFO: '🔵',
    };
    return emojiMap[severity] || '⚪';
  };

  return (
    <>
      <div className={styles['alerts-section']}>
        <div className={styles['alerts-header']}>
          <div className={styles['alerts-title']}>
            <span>🔔</span>
            <span>Alerts</span>
            {unreadCount > 0 && <div className={styles['alert-count-badge']}>{unreadCount}</div>}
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

        {alerts.length > 0 && (
          <div className={styles['alerts-summary']}>
            <div className={`${styles['summary-item']} ${styles['summary-critical']}`}>
              <div className={styles['summary-count']} style={{ color: '#DC2626' }}>
                {criticalCount}
              </div>
              <div className={styles['summary-label']}>Critical</div>
            </div>
            <div className={`${styles['summary-item']} ${styles['summary-warning']}`}>
              <div className={styles['summary-count']} style={{ color: '#D97706' }}>
                {warningCount}
              </div>
              <div className={styles['summary-label']}>Warnings</div>
            </div>
            <div className={`${styles['summary-item']} ${styles['summary-info']}`}>
              <div className={styles['summary-count']} style={{ color: '#0284C7' }}>
                {infoCount}
              </div>
              <div className={styles['summary-label']}>Info</div>
            </div>
          </div>
        )}

        {alerts.length === 0 ? (
          <div className={styles['empty-state']}>
            <div className={styles['empty-state-icon']}>✓</div>
            <div className={styles['empty-state-text']}>All systems operational</div>
          </div>
        ) : (
          <div className={styles['alerts-list']}>
            {alerts.map((alert) => (
              <div
                key={alert.id}
                className={`${styles['alert-item']} ${getAlertClass(alert.severity)}`}
                onClick={() => setSelectedAlert(alert)}
              >
                <div className={styles['alert-header']}>
                  <div className={styles['alert-title-row']}>
                    <span className={styles['alert-icon']}>{getTypeEmoji(alert.type)}</span>
                    <span className={styles['alert-title']}>{alert.title}</span>
                    <span className={styles['alert-time']}>{formatTimeAgo(alert.timestamp)}</span>
                  </div>
                </div>
                <div className={styles['alert-message']}>{alert.message}</div>
                {alert.requires_action && (
                  <div className={styles['alert-action']}>
                    👉 Tap for action required
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {selectedAlert && (
        <div className={styles['alert-detail-modal']} onClick={() => setSelectedAlert(null)}>
          <div className={styles['modal-content']} onClick={(e) => e.stopPropagation()}>
            <div className={styles['modal-header']}>
              <span style={{ fontSize: '24px' }}>{getTypeEmoji(selectedAlert.type)}</span>
              <div>
                <div className={styles['modal-title']}>{selectedAlert.title}</div>
                <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                  {getSeverityEmoji(selectedAlert.severity)} {selectedAlert.severity} • {formatTimeAgo(selectedAlert.timestamp)}
                </div>
              </div>
              <button className={styles['modal-close']} onClick={() => setSelectedAlert(null)}>
                ✕
              </button>
            </div>

            <div
              style={{
                padding: '12px',
                backgroundColor: 'var(--bg)',
                borderRadius: '8px',
                marginTop: '16px',
                lineHeight: 1.5,
              }}
            >
              {selectedAlert.message}
            </div>

            {selectedAlert.metadata && Object.keys(selectedAlert.metadata).length > 0 && (
              <div className={styles['modal-metadata']}>
                <div style={{ fontSize: '12px', fontWeight: 600, marginBottom: '8px' }}>
                  Additional Information
                </div>
                {Object.entries(selectedAlert.metadata).map(([key, value]) => (
                  <div key={key} className={styles['metadata-row']}>
                    <span className={styles['metadata-label']}>{key.toUpperCase()}</span>
                    <span className={styles['metadata-value']}>{String(value)}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </>
  );
}

function formatTimeAgo(timestamp: string): string {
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
    return new Date(timestamp).toLocaleDateString();
  } catch {
    return 'unknown';
  }
}

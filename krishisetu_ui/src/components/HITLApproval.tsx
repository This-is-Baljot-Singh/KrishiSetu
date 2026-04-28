import { useState } from 'react';
import type { ApprovalRequest } from '../types';
import apiService from '../services/api';
import styles from './HITLApproval.module.css';

interface Props {
  approval: ApprovalRequest;
  onDecision?: () => void;
}

type State = 'idle' | 'loading' | 'success' | 'error';

export default function HITLApproval({ approval, onDecision }: Props) {
  const [state, setState] = useState<State>('idle');
  const [error, setError] = useState<string>('');

  const handleApprove = async () => {
    setState('loading');
    setError('');
    try {
      await apiService.submitApprovalDecision(approval.id, true);
      setState('success');
      setTimeout(() => {
        onDecision?.();
      }, 2000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to submit approval');
      setState('error');
    }
  };

  const handleReject = async () => {
    setState('loading');
    setError('');
    try {
      await apiService.submitApprovalDecision(approval.id, false);
      setState('success');
      setTimeout(() => {
        onDecision?.();
      }, 2000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to reject approval');
      setState('error');
    }
  };

  const getExpirationText = () => {
    try {
      const expiresAt = new Date(approval.expires_at);
      const now = new Date();
      const diffMs = expiresAt.getTime() - now.getTime();
      const diffMins = Math.floor(diffMs / 60000);

      if (diffMins <= 0) {
        return 'Expired';
      } else if (diffMins < 60) {
        return `Expires in ${diffMins}m`;
      } else {
        const hours = Math.floor(diffMins / 60);
        return `Expires in ${hours}h`;
      }
    } catch {
      return 'Expiration time unknown';
    }
  };

  return (
    <div className={styles['approval-widget']}>
      {state === 'success' && (
        <div className={styles['success-message']}>
          ✓ Decision submitted successfully. Workflow resuming...
        </div>
      )}

      {state === 'error' && (
        <div className={styles['error-message']}>
          <div className={styles['error-message-text']}>⚠️ {error}</div>
          <button
            className={styles['retry-btn']}
            onClick={() => setState('idle')}
          >
            Try Again
          </button>
        </div>
      )}

      <div className={styles['approval-header']}>
        <span className={styles['approval-icon']}>👤</span>
        <div className={styles['approval-title-area']}>
          <div className={styles['approval-title']}>Proactive Re-route Alert</div>
          <div className={styles['approval-subtitle']}>
            Shipment: {approval.shipment_id}
          </div>
        </div>
        <div className={styles['expiration-badge']}>
          ⏱️ {getExpirationText()}
        </div>
      </div>

      <div className={styles['approval-content']}>
        <div className={styles['cost-section']}>
          <div className={styles['cost-label']}>💰 Cost Impact</div>
          <div className={styles['cost-comparison']}>
            <div className={styles['cost-value']}>₹{approval.current_cost}</div>
            <span className={styles['cost-arrow']}>→</span>
            <div className={styles['cost-value']}>₹{approval.proposed_cost}</div>
          </div>
          <div className={styles['cost-increase-indicator']}>
            ↑ {approval.cost_increase_percent.toFixed(2)}%
          </div>
        </div>

        <div className={styles['route-section']}>
          <div className={styles['cost-label']}>🗺️ Route Optimization</div>
          <div className={styles['route-description']}>
            <strong>Current:</strong> {approval.current_route}
          </div>
          <div className={styles['route-description']}>
            <strong>Proposed:</strong> {approval.proposed_route}
          </div>
        </div>
      </div>

      <div className={styles['approval-reason']}>
        <div className={styles['approval-reason-label']}>Reason for Change</div>
        <div>{approval.reason}</div>
      </div>

      <div className={styles['action-buttons']}>
        <button
          className={styles['approve-btn']}
          onClick={handleApprove}
          disabled={state === 'loading' || state === 'success'}
        >
          {state === 'loading' ? (
            <>
              <div className={styles['loading-spinner']} />
              Processing...
            </>
          ) : (
            <>✓ Approve</>
          )}
        </button>
        <button
          className={styles['reject-btn']}
          onClick={handleReject}
          disabled={state === 'loading' || state === 'success'}
        >
          {state === 'loading' ? (
            <>
              <div className={styles['loading-spinner']} />
              Processing...
            </>
          ) : (
            <>✕ Reject</>
          )}
        </button>
      </div>
    </div>
  );
}

import { useEffect, useState } from 'react';
import type { AgentStatus as AgentStatusType } from '../types';
import { getStatusColor, getStatusIcon } from '../utils/format';
import styles from './AgentStatus.module.css';

interface Props {
  agents: AgentStatusType[];
  isLoading: boolean;
  onRefresh: () => void;
}

export default function AgentStatus({ agents, isLoading, onRefresh }: Props) {
  const [expandedAgent, setExpandedAgent] = useState<string | null>(null);

  const getStatusClass = (status: string) => {
    switch (status) {
      case 'THINKING':
        return styles.thinking;
      case 'PROCESSING':
        return styles.processing;
      case 'WAITING_FOR_APPROVAL':
        return styles.waiting;
      default:
        return '';
    }
  };

  const getStatusBadgeClass = (status: string) => {
    switch (status) {
      case 'IDLE':
        return styles['status-idle'];
      case 'THINKING':
        return styles['status-thinking'];
      case 'PROCESSING':
        return styles['status-processing'];
      case 'WAITING_FOR_APPROVAL':
        return styles['status-waiting'];
      default:
        return styles['status-idle'];
    }
  };

  return (
    <div className={styles['agent-status-section']}>
      <div className={styles['section-header']}>
        <div className={styles['section-title']}>
          <span>⚙️</span>
          <span>Agent Orchestration</span>
          <div className={styles['agent-count-badge']}>{agents.length}</div>
        </div>
        {isLoading && <div className={styles['spinner-mini']} />}
      </div>

      {agents.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '32px', color: 'var(--text-secondary)' }}>
          <p>No agents available</p>
        </div>
      ) : (
        <div className={styles['agents-grid']}>
          {agents.map((agent) => (
            <div
              key={agent.type}
              className={`${styles['agent-card']} ${getStatusClass(agent.status)}`}
              onClick={() => setExpandedAgent(expandedAgent === agent.type ? null : agent.type)}
              style={{ cursor: 'pointer' }}
            >
              <div className={styles['agent-header']}>
                <div className={styles['agent-name']}>
                  <div className={styles['agent-title']}>{agent.name}</div>
                  <div className={styles['agent-type']}>{agent.type}</div>
                </div>
                <div className={`${styles['agent-status-badge']} ${getStatusBadgeClass(agent.status)}`}>
                  <span>{getStatusIcon(agent.status)}</span>
                  <span>{agent.status}</span>
                </div>
              </div>

              <div className={styles['agent-info']}>
                <div className={styles['info-row']}>
                  <span className={styles['info-label']}>Model</span>
                  <span className={styles['info-value']}>{agent.model_name}</span>
                </div>
                <div className={styles['info-row']}>
                  <span className={styles['info-label']}>Progress</span>
                  <span className={styles['info-value']}>{agent.progress_percent}%</span>
                </div>
                <div className={styles['info-row']}>
                  <span className={styles['info-label']}>Activity</span>
                  <span className={styles['info-value']}>{formatTimeAgo(agent.last_activity)}</span>
                </div>

                <div className={styles['progress-container']}>
                  <div className={styles['progress-bar']}>
                    <div
                      className={styles['progress-fill']}
                      style={{ width: `${agent.progress_percent}%` }}
                    />
                  </div>
                </div>

                {expandedAgent === agent.type && (
                  <div className={styles['task-description']}>
                    <strong>Current Task:</strong>
                    <p>{agent.current_task}</p>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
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

import { useEffect, useState, useRef } from 'react';
import type { Shipment, AgentStatus, Alert, ApprovalRequest } from '../types';
import apiService from '../services/api';
import AgentStatusComponent from './AgentStatus';
import ActiveShipmentsComponent from './ActiveShipments';
import AlertsComponent from './Alerts';
import HITLApprovalComponent from './HITLApproval';
import styles from './Dashboard.module.css';

type Section = 'agents' | 'shipments' | 'alerts' | 'approvals';

export default function Dashboard() {
  const [shipments, setShipments] = useState<Shipment[]>([]);
  const [agents, setAgents] = useState<AgentStatus[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [approvals, setApprovals] = useState<ApprovalRequest[]>([]);

  const [isLoadingShipments, setIsLoadingShipments] = useState(false);
  const [isLoadingAgents, setIsLoadingAgents] = useState(false);
  const [isLoadingAlerts, setIsLoadingAlerts] = useState(false);
  const [isLoadingApprovals, setIsLoadingApprovals] = useState(false);

  const [expandedSections, setExpandedSections] = useState<Set<Section>>(
    new Set(['agents', 'shipments', 'alerts'])
  );

  const timersRef = useRef<NodeJS.Timeout[]>([]);

  useEffect(() => {
    fetchAllData();
    setupPeriodicRefresh();

    return () => {
      timersRef.current.forEach((timer) => clearTimeout(timer));
    };
  }, []);

  const fetchAllData = async () => {
    await Promise.all([
      fetchShipments(),
      fetchAgents(),
      fetchAlerts(),
      fetchApprovals(),
    ]);
  };

  const fetchShipments = async () => {
    setIsLoadingShipments(true);
    try {
      const data = await apiService.fetchActiveShipments();
      setShipments(data);
    } catch (error) {
      console.error('Failed to fetch shipments:', error);
    } finally {
      setIsLoadingShipments(false);
    }
  };

  const fetchAgents = async () => {
    setIsLoadingAgents(true);
    try {
      const data = await apiService.fetchAgentStatuses();
      setAgents(data);
    } catch (error) {
      console.error('Failed to fetch agents:', error);
    } finally {
      setIsLoadingAgents(false);
    }
  };

  const fetchAlerts = async () => {
    setIsLoadingAlerts(true);
    try {
      // Mock alerts for now - replace with real API call when endpoint is ready
      // const data = await apiService.fetchAlerts();
      // setAlerts(data);
      setAlerts([
        {
          id: '1',
          shipment_id: 'SHP-001',
          type: 'COST_INCREASE',
          severity: 'CRITICAL',
          title: 'Cost Increase Alert',
          message: 'Heat corridor detected. Proposed route increases cost by 15%',
          timestamp: new Date().toISOString(),
          is_read: false,
          requires_action: true,
        },
      ]);
    } catch (error) {
      console.error('Failed to fetch alerts:', error);
    } finally {
      setIsLoadingAlerts(false);
    }
  };

  const fetchApprovals = async () => {
    setIsLoadingApprovals(true);
    try {
      const data = await apiService.fetchPendingApprovals();
      setApprovals(data);
      if (data.length > 0) {
        expandSection('approvals');
      }
    } catch (error) {
      console.error('Failed to fetch approvals:', error);
    } finally {
      setIsLoadingApprovals(false);
    }
  };

  const setupPeriodicRefresh = () => {
    // Refresh agents every 3 seconds
    const agentTimer = setInterval(() => {
      fetchAgents();
    }, 3000);

    // Refresh shipments every 10 seconds
    const shipmentsTimer = setInterval(() => {
      fetchShipments();
    }, 10000);

    // Refresh alerts every 15 seconds
    const alertsTimer = setInterval(() => {
      fetchAlerts();
    }, 15000);

    // Check for new approvals every 5 seconds
    const approvalsTimer = setInterval(() => {
      fetchApprovals();
    }, 5000);

    timersRef.current = [agentTimer, shipmentsTimer, alertsTimer, approvalsTimer];
  };

  const toggleSection = (section: Section) => {
    const newExpanded = new Set(expandedSections);
    if (newExpanded.has(section)) {
      newExpanded.delete(section);
    } else {
      newExpanded.add(section);
    }
    setExpandedSections(newExpanded);
  };

  const expandSection = (section: Section) => {
    const newExpanded = new Set(expandedSections);
    newExpanded.add(section);
    setExpandedSections(newExpanded);
  };

  const criticalAlerts = alerts.filter((a) => a.severity === 'CRITICAL').length;

  return (
    <div className={styles['dashboard']}>
      {/* Header */}
      <header className={styles['app-header']}>
        <div className={styles['header-content']}>
          <div className={styles['header-title']}>
            <div className={styles['app-title']}>KrishiSetu Dashboard</div>
            <div className={styles['app-subtitle']}>🌾 Cold Chain Orchestration</div>
          </div>
          <div className={styles['header-actions']}>
            <button className={styles['notification-button']}>
              🔔
              {approvals.length > 0 && (
                <div className={styles['notification-badge']}>
                  {approvals.length > 9 ? '9+' : approvals.length}
                </div>
              )}
            </button>
            <button className={styles['notification-button']}>⚙️</button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className={styles['main-content']}>
        <div className={styles['content-container']}>
          {/* Stats Row */}
          <div className={styles['stats-row']}>
            <div className={styles['stat-card']}>
              <div className={styles['stat-icon']}>🚚</div>
              <div className={styles['stat-value']}>{shipments.length}</div>
              <div className={styles['stat-label']}>Active</div>
            </div>
            <div className={styles['stat-card']}>
              <div className={styles['stat-icon']}>⚙️</div>
              <div className={styles['stat-value']}>{agents.length}</div>
              <div className={styles['stat-label']}>Agents</div>
            </div>
            <div className={styles['stat-card']}>
              <div className={styles['stat-icon']}>⚠️</div>
              <div className={styles['stat-value']}>{alerts.length}</div>
              <div className={styles['stat-label']}>Alerts</div>
            </div>
            <div className={styles['stat-card']}>
              <div className={styles['stat-icon']}>👤</div>
              <div className={styles['stat-value']}>{approvals.length}</div>
              <div className={styles['stat-label']}>Approvals</div>
            </div>
          </div>

          {/* Urgent Banner */}
          {approvals.length > 0 && (
            <div className={styles['urgent-banner']}>
              <span className={styles['urgent-icon']}>⏱️</span>
              <div className={styles['urgent-content']}>
                <div className={styles['urgent-title']}>
                  {approvals.length} Pending Approval
                </div>
                <div className={styles['urgent-message']}>
                  Cost increases awaiting your decision
                </div>
              </div>
              <span className={styles['urgent-arrow']}>→</span>
            </div>
          )}

          {/* Sections */}
          <div className={styles['sections']}>
            {/* Agent Status Section */}
            <div className={styles['section-wrapper']}>
              <div
                className={styles['section-toggle']}
                onClick={() => toggleSection('agents')}
              >
                <div className={styles['section-toggle-title']}>
                  <span>⚙️</span>
                  <span>Agent Orchestration</span>
                  <div className={styles['section-count-badge']}>{agents.length}</div>
                </div>
                <div
                  className={`${styles['section-toggle-icon']} ${
                    expandedSections.has('agents') ? styles['expanded'] : ''
                  }`}
                >
                  ▼
                </div>
              </div>
              {expandedSections.has('agents') && (
                <div className={styles['section-content']}>
                  <AgentStatusComponent
                    agents={agents}
                    isLoading={isLoadingAgents}
                    onRefresh={fetchAgents}
                  />
                </div>
              )}
            </div>

            {/* Active Shipments Section */}
            <div className={styles['section-wrapper']}>
              <div
                className={styles['section-toggle']}
                onClick={() => toggleSection('shipments')}
              >
                <div className={styles['section-toggle-title']}>
                  <span>🚚</span>
                  <span>Active Shipments</span>
                  <div className={styles['section-count-badge']}>
                    {shipments.length}
                  </div>
                </div>
                <div
                  className={`${styles['section-toggle-icon']} ${
                    expandedSections.has('shipments') ? styles['expanded'] : ''
                  }`}
                >
                  ▼
                </div>
              </div>
              {expandedSections.has('shipments') && (
                <div className={styles['section-content']}>
                  <ActiveShipmentsComponent
                    shipments={shipments}
                    isLoading={isLoadingShipments}
                    onRefresh={fetchShipments}
                  />
                </div>
              )}
            </div>

            {/* Pending Approvals Section */}
            {approvals.length > 0 && (
              <div className={styles['section-wrapper']}>
                <div
                  className={styles['section-toggle']}
                  onClick={() => toggleSection('approvals')}
                >
                  <div className={styles['section-toggle-title']}>
                    <span>👤</span>
                    <span>Pending Approvals</span>
                    <div className={styles['section-count-badge']}>
                      {approvals.length}
                    </div>
                  </div>
                  <div
                    className={`${styles['section-toggle-icon']} ${
                      expandedSections.has('approvals') ? styles['expanded'] : ''
                    }`}
                  >
                    ▼
                  </div>
                </div>
                {expandedSections.has('approvals') && (
                  <div className={styles['section-content']}>
                    <div style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
                      {approvals.map((approval) => (
                        <HITLApprovalComponent
                          key={approval.id}
                          approval={approval}
                          onDecision={fetchApprovals}
                        />
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Alerts Section */}
            <div className={styles['section-wrapper']}>
              <div
                className={styles['section-toggle']}
                onClick={() => toggleSection('alerts')}
              >
                <div className={styles['section-toggle-title']}>
                  <span>🔔</span>
                  <span>Alerts</span>
                  {criticalAlerts > 0 && (
                    <div
                      className={styles['section-count-badge']}
                      style={{ background: '#FEE2E2', color: '#DC2626' }}
                    >
                      {criticalAlerts}
                    </div>
                  )}
                </div>
                <div
                  className={`${styles['section-toggle-icon']} ${
                    expandedSections.has('alerts') ? styles['expanded'] : ''
                  }`}
                >
                  ▼
                </div>
              </div>
              {expandedSections.has('alerts') && (
                <div className={styles['section-content']}>
                  <AlertsComponent
                    alerts={alerts}
                    isLoading={isLoadingAlerts}
                    onRefresh={fetchAlerts}
                  />
                </div>
              )}
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className={styles['page-footer']}>
        <p>🌾 KrishiSetu © 2026 • Powered by AI-driven cold chain orchestration</p>
      </footer>
    </div>
  );
}

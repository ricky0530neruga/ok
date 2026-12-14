import { ReloadOutlined } from '@ant-design/icons';
import { Alert, Button, Card, Col, Descriptions, Row, Space, Typography } from 'antd';

import { API_BASE } from '../api';
import { StateTag } from '../components/DbStatus';
import { ROLE_LABEL, nodeState } from '../dbStatus';

const dash = (v) => (v === null || v === undefined || v === '' ? '—' : v);

// 單一台資料庫的卡片
const NodeCard = ({ role, node, isDark }) => {
  const state = nodeState(node);
  const rep = node?.replication;

  const items = [
    { key: 'state', label: '狀態', children: <StateTag state={state} /> },
    { key: 'host', label: '主機', children: node?.host ? `${node.host}:${dash(node.port)}` : '未設定' },
    { key: 'latency', label: '回應時間', children: node?.latency_ms != null ? `${node.latency_ms} ms` : '—' },
    { key: 'server_id', label: 'server_id', children: dash(node?.server_id) },
    { key: 'version', label: '版本', children: dash(node?.version) },
    { key: 'read_only', label: '唯讀', children: node?.read_only == null ? '—' : node.read_only ? '是' : '否' },
    {
      key: 'gtid',
      label: role === 'primary' ? 'GTID（已寫入）' : 'GTID（已套用）',
      children: <Typography.Text code>{dash(node?.gtid)}</Typography.Text>,
    },
  ];

  if (role === 'replica' && rep?.configured) {
    items.push(
      { key: 'io', label: 'IO 執行緒', children: rep.io_running },
      { key: 'sql', label: 'SQL 執行緒', children: rep.sql_running },
      { key: 'lag', label: '落後秒數', children: rep.seconds_behind == null ? '—（未連上主庫）' : `${rep.seconds_behind} 秒` },
    );
  }

  const errors = [node?.error, rep?.error, rep?.last_io_error, rep?.last_sql_error].filter(Boolean);

  return (
    <Card
      title={ROLE_LABEL[role]}
      style={{
        height: '100%',
        border: isDark ? '1px solid rgba(0,212,255,0.25)' : undefined,
        boxShadow: isDark ? '0 0 24px rgba(0,212,255,0.08)' : 'none',
      }}
    >
      <Descriptions column={1} size="small" items={items} />
      {errors.map((msg) => (
        <Alert key={msg} type={state.level === 'down' ? 'error' : 'warning'} showIcon message={msg} style={{ marginTop: 12 }} />
      ))}
    </Card>
  );
};

// 同步狀態的總結
const syncSummary = (data) => {
  if (!data) return null;
  if (data.in_sync === true) {
    return { type: 'success', message: '主從同步中：兩邊的 GTID 一致' };
  }
  if (data.in_sync === false) {
    return {
      type: 'warning',
      message: '從庫尚未追上主庫',
      description: `主庫 ${data.primary.gtid}，從庫 ${data.replica.gtid}。寫入量大時短暫落後屬正常，持續不一致就要檢查複寫。`,
    };
  }
  return { type: 'info', message: '無法比對同步狀態：主庫或從庫目前連不上' };
};

// 資料庫狀態頁：主庫、從庫在線狀態與複寫細節
const DbStatusPage = ({ isDark, dbStatus }) => {
  const { data, error, refresh } = dbStatus;
  const summary = syncSummary(data);

  return (
    <div style={{ display: 'grid', gap: 24, gridTemplateColumns: 'minmax(0, 1fr)' }}>
      <Space wrap style={{ justifyContent: 'space-between', width: '100%' }}>
        <Typography.Text type="secondary">
          每 15 秒自動檢查一次
          {data && `・上次檢查 ${new Date(data.checked_at).toLocaleTimeString('zh-TW')}`}
        </Typography.Text>
        <Button icon={<ReloadOutlined />} onClick={refresh}>
          立即檢查
        </Button>
      </Space>

      {error ? (
        <Alert
          type="error"
          showIcon
          message="無法連到後端 API"
          description={`${API_BASE}：${error.message}。API 沒開時無法得知資料庫狀態，請先在 backend/ 啟動 API。`}
        />
      ) : (
        summary && <Alert showIcon {...summary} />
      )}

      <Row gutter={[24, 24]}>
        {['primary', 'replica'].map((role) => (
          <Col key={role} xs={24} lg={12}>
            <NodeCard role={role} node={data?.[role]} isDark={isDark} />
          </Col>
        ))}
      </Row>
    </div>
  );
};

export default DbStatusPage;

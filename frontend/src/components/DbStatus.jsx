import { CheckCircleFilled, CloseCircleFilled, ExclamationCircleFilled, LoadingOutlined } from '@ant-design/icons';
import { Space, Tag, Tooltip } from 'antd';

import { ROLE_LABEL, nodeState } from '../dbStatus';

// 資料庫狀態的顯示元件。狀態色一律搭配圖示和文字，不只靠顏色。

const LEVEL_TAG = {
  ok: { color: 'success', icon: <CheckCircleFilled /> },
  warn: { color: 'warning', icon: <ExclamationCircleFilled /> },
  down: { color: 'error', icon: <CloseCircleFilled /> },
  unknown: { color: 'default', icon: <LoadingOutlined /> },
};

export const StateTag = ({ state, prefix }) => {
  const { color, icon } = LEVEL_TAG[state.level];
  return (
    <Tag color={color} icon={icon} style={{ marginInlineEnd: 0 }}>
      {prefix ? `${prefix} ${state.text}` : state.text}
    </Tag>
  );
};

// 標題列上的小燈號：主庫、從庫各一個，滑過顯示細節；點擊可切到資料庫狀態頁
export const DbStatusBadges = ({ status, onClick }) => {
  if (status.error) {
    return (
      <Tooltip title={`無法連到後端 API：${status.error.message}`}>
        <span onClick={onClick} style={{ cursor: 'pointer' }}>
          <StateTag state={{ level: 'down', text: 'API 離線' }} />
        </span>
      </Tooltip>
    );
  }

  const data = status.data;
  return (
    <Space size={8} onClick={onClick} style={{ cursor: 'pointer' }}>
      {['primary', 'replica'].map((role) => {
        const node = data?.[role];
        const tip = node
          ? node.online
            ? `${node.host}:${node.port}・回應 ${node.latency_ms} ms`
            : `${node.host ?? '未設定'}：${node.error}`
          : '檢查中';
        return (
          <Tooltip key={role} title={tip}>
            <span>
              <StateTag state={nodeState(node)} prefix={ROLE_LABEL[role]} />
            </span>
          </Tooltip>
        );
      })}
    </Space>
  );
};

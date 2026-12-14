// 資料庫狀態的判定（給 components/DbStatus.jsx 和 pages/DbStatusPage.jsx 共用）

export const ROLE_LABEL = { primary: '主庫', replica: '從庫' };

// 每 15 秒向後端查一次主從狀態
export const DB_STATUS_PATH = '/api/db/status';
export const DB_STATUS_REFRESH_MS = 15000;

// 回傳 { level, text }：level 是 ok / warn / down / unknown
export function nodeState(node) {
  if (!node) return { level: 'unknown', text: '檢查中' };
  if (!node.online) return { level: 'down', text: '離線' };
  if (node.role === 'replica') {
    const rep = node.replication;
    if (rep?.healthy === false) return { level: 'warn', text: '在線・同步異常' };
    if (rep?.healthy == null) return { level: 'warn', text: '在線・無法讀取複寫狀態' };
  }
  return { level: 'ok', text: '在線' };
}

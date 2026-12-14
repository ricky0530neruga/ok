import React from 'react';
import {
  BarChartOutlined,
  DatabaseOutlined,
  DollarOutlined,
  EnvironmentOutlined,
  LineChartOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  TableOutlined,
  SunOutlined,
  MoonOutlined,
} from '@ant-design/icons';
import { Button, Layout, Menu, theme as antdTheme } from 'antd';

import SkillsPage from '../pages/SkillsPage';
import CityPage from '../pages/CityPage';
import SalaryPage from '../pages/SalaryPage';
import TrendPage from '../pages/TrendPage';
import JobsPage from '../pages/JobsPage';
import DbStatusPage from '../pages/DbStatusPage';
import { DbStatusBadges } from './DbStatus';
import { useApi } from '../api';
import { DB_STATUS_PATH, DB_STATUS_REFRESH_MS } from '../dbStatus';

const { Header, Content, Sider } = Layout;

// 選單項目與對應頁面
const PAGES = [
  { key: 'skills', icon: BarChartOutlined, label: '技能需求', page: SkillsPage },
  { key: 'city', icon: EnvironmentOutlined, label: '地區分布', page: CityPage },
  { key: 'salary', icon: DollarOutlined, label: '薪資分布', page: SalaryPage },
  { key: 'trend', icon: LineChartOutlined, label: '產業趨勢', page: TrendPage },
  { key: 'jobs', icon: TableOutlined, label: '職缺列表', page: JobsPage },
  { key: 'db', icon: DatabaseOutlined, label: '資料庫狀態', page: DbStatusPage },
];

const items = PAGES.map(({ key, icon, label }) => ({
  key,
  icon: React.createElement(icon),
  label,
}));

const AppLayout = ({ theme, setTheme }) => {
  const [collapsed, setCollapsed] = React.useState(false);
  const [pageKey, setPageKey] = React.useState(PAGES[0].key);
  const {
    token: { colorBorder },
  } = antdTheme.useToken();
  const isDark = theme === 'dark';
  const Page = PAGES.find((p) => p.key === pageKey).page;

  // 主從資料庫狀態：在這裡輪詢一次，同時給標題列燈號和資料庫狀態頁使用
  const dbStatus = useApi(DB_STATUS_PATH, DB_STATUS_REFRESH_MS);

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          padding: '0 24px',
          borderBottom: `1px solid ${colorBorder}`,
        }}
      >
        <h1
          style={{
            margin: 0,
            // 視窗窄時縮小字級，仍放不下就以「…」截斷，不換行撐破標題列
            fontSize: 'clamp(18px, 2.2vw, 28px)',
            flex: 1,
            minWidth: 0,
            whiteSpace: 'nowrap',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            background: 'linear-gradient(90deg, #00d4ff, #7c3aed)',
            WebkitBackgroundClip: 'text',
            color: 'transparent',
          }}
        >
          台灣 Python／AI 工程師職缺與技能需求分析系統
        </h1>
        <div style={{ display: 'flex', alignItems: 'center', gap: 16, flexShrink: 0, marginLeft: 16 }}>
          <DbStatusBadges status={dbStatus} onClick={() => setPageKey('db')} />
          <Button
            type="text"
            size="large"
            icon={isDark ? <SunOutlined /> : <MoonOutlined />}
            onClick={() => setTheme(isDark ? 'light' : 'dark')}
          />
        </div>
      </Header>
      <Layout>
        <Sider
          collapsible
          collapsed={collapsed}
          theme={theme}
          width={190}            // 側邊欄欄位寬度
          collapsedWidth={50}    // 收合時側邊欄欄位寬度
          trigger={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
          onCollapse={setCollapsed}
          style={{ borderRight: `1px solid ${colorBorder}` }}
        >
          <Menu
            theme={theme}
            mode="inline"
            selectedKeys={[pageKey]}
            onClick={({ key }) => setPageKey(key)}
            items={items}
            style={{ 
              borderInlineEnd: 'none',
              paddingTop: 20, // 改在這裡加上頂部列與下方區域的間距 20px，讓選單往下移但邊框線不中斷
            }}
          />
        </Sider>
        <Content style={{ margin: 24 }}>
          <Page isDark={isDark} dbStatus={dbStatus} />
        </Content>
      </Layout>
    </Layout>
  );
};

export default AppLayout;
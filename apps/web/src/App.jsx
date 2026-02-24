import { Button, Layout, Menu, Select, Space } from 'antd'
import { Link, Route, Routes, useLocation } from 'react-router-dom'
import MeetingsPage from './pages/MeetingsPage'
import MeetingDetailPage from './pages/MeetingDetailPage'
import { useI18n } from './i18n/I18nProvider'

const { Header, Content } = Layout

export default function App() {
  const { t, language, setLanguage } = useI18n()
  const location = useLocation()
  const selected = location.pathname.startsWith('/meetings') ? 'meetings' : 'home'

  return (
    <Layout>
      <Header style={{ background: '#0b1f44', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ color: '#fff', fontWeight: 700, letterSpacing: 0.3 }}>{t('app.title')}</div>
        <Space size={12}>
          <Menu
            mode="horizontal"
            selectedKeys={[selected]}
            theme="dark"
            style={{ minWidth: 260, background: '#0b1f44' }}
            items={[{ key: 'meetings', label: <Link to="/meetings">{t('nav.meetings')}</Link> }]}
          />
          <Select
            value={language}
            onChange={setLanguage}
            options={[
              { label: t('app.english'), value: 'en' },
              { label: t('app.chinese'), value: 'zh' },
            ]}
            style={{ width: 120 }}
          />
        </Space>
      </Header>
      <Content>
        <div className="page-shell">
          <Routes>
            <Route path="/" element={<MeetingsPage />} />
            <Route path="/meetings" element={<MeetingsPage />} />
            <Route path="/meetings/:meetingId" element={<MeetingDetailPage />} />
            <Route
              path="*"
              element={
                <div className="panel">
                  <p>{t('app.pageNotFound')}</p>
                  <Button type="primary">
                    <Link to="/meetings">{t('app.backToMeetings')}</Link>
                  </Button>
                </div>
              }
            />
          </Routes>
        </div>
      </Content>
    </Layout>
  )
}


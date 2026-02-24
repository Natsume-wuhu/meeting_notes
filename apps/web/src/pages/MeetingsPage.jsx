import { useEffect, useMemo, useState } from 'react'
import { Button, Space, Table, Tag, Typography } from 'antd'
import { Link } from 'react-router-dom'
import api from '../api'
import AsrConfigModal from '../components/AsrConfigModal'
import CreateMeetingModal from '../components/CreateMeetingModal'
import { useI18n } from '../i18n/I18nProvider'

const { Title } = Typography

export default function MeetingsPage() {
  const { t } = useI18n()
  const [data, setData] = useState([])
  const [loading, setLoading] = useState(false)
  const [open, setOpen] = useState(false)
  const [configOpen, setConfigOpen] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const resp = await api.get('/meetings')
      setData(resp.data.items || [])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const columns = useMemo(
    () => [
      {
        title: t('meetings.tableMeetingType'),
        dataIndex: 'meeting_type',
        render: (v) => {
          const labels = {
            general: t('meetingTypes.general'),
            project_sync: t('meetingTypes.projectSync'),
            retrospective: t('meetingTypes.retrospective'),
            interview: t('meetingTypes.interview'),
          }
          return labels[v] || v || t('meetingTypes.general')
        },
      },
      {
        title: t('meetings.tableMeetingTitle'),
        dataIndex: 'title',
        render: (_, row) => <Link to={`/meetings/${row.meeting_id}`}>{row.title}</Link>,
      },
      {
        title: t('meetings.tableAudio'),
        dataIndex: 'has_audio',
        render: (v) => (v ? <Tag color="blue">{t('meetings.uploaded')}</Tag> : <Tag>{t('meetings.notUploaded')}</Tag>),
      },
      {
        title: t('meetings.tableTranscript'),
        dataIndex: 'latest_transcript_at',
        render: (v) => (v ? <Tag color="green">{t('meetings.ready')}</Tag> : <Tag>{t('meetings.notGenerated')}</Tag>),
      },
      {
        title: t('meetings.tableSummary'),
        dataIndex: 'latest_summary_at',
        render: (v) => (v ? <Tag color="purple">{t('meetings.ready')}</Tag> : <Tag>{t('meetings.notGenerated')}</Tag>),
      },
    ],
    [t]
  )

  return (
    <div className="panel">
      <div className="title-row">
        <Title level={3} style={{ margin: 0 }}>
          {t('meetings.title')}
        </Title>
        <Space>
          <Button onClick={() => setConfigOpen(true)}>{t('meetings.asrConfig')}</Button>
          <Button onClick={load}>{t('common.refresh')}</Button>
          <Button type="primary" onClick={() => setOpen(true)}>
            {t('meetings.createMeeting')}
          </Button>
        </Space>
      </div>
      <Table rowKey="meeting_id" columns={columns} dataSource={data} loading={loading} />
      <CreateMeetingModal open={open} onClose={() => setOpen(false)} onCreated={load} />
      <AsrConfigModal open={configOpen} onClose={() => setConfigOpen(false)} />
    </div>
  )
}


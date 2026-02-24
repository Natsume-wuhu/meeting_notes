import { useEffect, useMemo, useRef, useState } from 'react'
import { Button, Card, Descriptions, Divider, Space, Tag, Typography, message } from 'antd'
import { useParams } from 'react-router-dom'
import api from '../api'
import AudioUploader from '../components/AudioUploader'
import { useI18n } from '../i18n/I18nProvider'

const { Title, Paragraph } = Typography

export default function MeetingDetailPage() {
  const { t } = useI18n()
  const { meetingId } = useParams()
  const [meeting, setMeeting] = useState(null)
  const [transcript, setTranscript] = useState(null)
  const [summary, setSummary] = useState(null)
  const [job, setJob] = useState(null)
  const [loading, setLoading] = useState(false)
  const [showTranscriptRaw, setShowTranscriptRaw] = useState(false)
  const [showSummaryRaw, setShowSummaryRaw] = useState(false)
  const lastJobStatusRef = useRef(null)

  const loadMeeting = async () => {
    const resp = await api.get(`/meetings/${meetingId}`)
    setMeeting(resp.data)
  }

  const loadTranscript = async () => {
    try {
      const resp = await api.get(`/meetings/${meetingId}/transcript`)
      setTranscript(resp.data)
    } catch {
      setTranscript(null)
    }
  }

  const loadSummary = async () => {
    try {
      const resp = await api.get(`/meetings/${meetingId}/summary`)
      setSummary(resp.data)
    } catch {
      setSummary(null)
    }
  }

  const refreshAll = async () => {
    setLoading(true)
    try {
      await Promise.all([loadMeeting(), loadTranscript(), loadSummary()])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    refreshAll()
  }, [meetingId])

  useEffect(() => {
    if (job?.status && job.status !== lastJobStatusRef.current) {
      if (job.status === 'SUCCEEDED') {
        message.success(t('meetingDetail.jobSucceeded'))
      } else if (job.status === 'FAILED') {
        message.error(t('meetingDetail.jobFailed'))
      }
      lastJobStatusRef.current = job.status
    }
  }, [job?.status, t])

  useEffect(() => {
    if (!job?.job_id) return
    if (job.status === 'SUCCEEDED' || job.status === 'FAILED') {
      refreshAll()
      const retryTimer = setTimeout(() => {
        refreshAll()
      }, 1500)
      return () => clearTimeout(retryTimer)
    }
    const timer = setInterval(async () => {
      const resp = await api.get(`/jobs/${job.job_id}`)
      setJob(resp.data)
    }, 2000)
    return () => clearInterval(timer)
  }, [job?.job_id, job?.status])

  const runJob = async (path, doneMsg) => {
    try {
      const resp = await api.post(path)
      setJob(resp.data)
      message.info(doneMsg)
    } catch {
      message.error(t('meetingDetail.submitJobFailed'))
    }
  }

  const transcriptText = useMemo(() => {
    const segments = transcript?.segments || []
    if (!segments.length) {
      return transcript?.raw_text || t('meetingDetail.noTranscript')
    }

    const formatTime = (ms) => {
      const totalSeconds = Math.max(0, Math.floor((Number(ms) || 0) / 1000))
      const minutes = String(Math.floor(totalSeconds / 60)).padStart(2, '0')
      const seconds = String(totalSeconds % 60).padStart(2, '0')
      return `${minutes}:${seconds}`
    }

    return segments
      .map((s) => {
        const rawSpeaker = (s?.speaker || '').trim()
        const speaker = rawSpeaker && !/^(speaker\b|default$)/i.test(rawSpeaker)
          ? rawSpeaker
          : t('meetingDetail.defaultSpeaker')
        const start = formatTime(s?.start_ms)
        const end = formatTime(s?.end_ms)
        return `[${start}-${end}] ${speaker} ${s?.text || ''}`.trim()
      })
      .join('\n')
  }, [transcript, t])

  const summaryRawText = useMemo(() => {
    if (!summary) return t('meetingDetail.noSummary')
    return summary.raw_output || JSON.stringify(summary, null, 2)
  }, [summary, t])

  const listSeparator = t('common.listSeparator')
  const meetingTypeLabels = {
    general: t('meetingTypes.general'),
    project_sync: t('meetingTypes.projectSync'),
    retrospective: t('meetingTypes.retrospective'),
    interview: t('meetingTypes.interview'),
  }

  return (
    <Space direction="vertical" size={16} style={{ width: '100%' }}>
      <Card loading={loading}>
        <div className="title-row">
          <Title level={3} style={{ margin: 0 }}>{meeting?.title || t('meetingDetail.fallbackTitle')}</Title>
          <Space>
            <Button onClick={refreshAll}>{t('common.refresh')}</Button>
            <AudioUploader meetingId={meetingId} onUploaded={refreshAll} />
            <Button onClick={() => runJob(`/meetings/${meetingId}/jobs/transcribe`, t('meetingDetail.transcribeSubmitted'))}>
              {t('meetingDetail.generateTranscript')}
            </Button>
            <Button onClick={() => runJob(`/meetings/${meetingId}/jobs/summarize`, t('meetingDetail.summarySubmitted'))}>
              {t('meetingDetail.generateSummary')}
            </Button>
            <Button type="primary" onClick={() => runJob(`/meetings/${meetingId}/jobs/full-pipeline`, t('meetingDetail.fullPipelineSubmitted'))}>
              {t('meetingDetail.oneClickGenerate')}
            </Button>
          </Space>
        </div>

        {meeting && (
          <Descriptions bordered size="small" column={2}>
            <Descriptions.Item label={t('meetingDetail.meetingId')}>{meeting.meeting_id}</Descriptions.Item>
            <Descriptions.Item label={t('meetingDetail.audio')}>{meeting.has_audio ? t('meetings.uploaded') : t('meetings.notUploaded')}</Descriptions.Item>
            <Descriptions.Item label={t('meetingDetail.meetingType')}>
              {meetingTypeLabels[meeting.meeting_type] || meeting.meeting_type || t('meetingTypes.general')}
            </Descriptions.Item>
            <Descriptions.Item label={t('meetingDetail.latestTranscript')}>{meeting.latest_transcript_at || t('common.unknown')}</Descriptions.Item>
            <Descriptions.Item label={t('meetingDetail.latestSummary')}>{meeting.latest_summary_at || t('common.unknown')}</Descriptions.Item>
          </Descriptions>
        )}

        {job && (
          <div style={{ marginTop: 16 }}>
            <Tag color={job.status === 'SUCCEEDED' ? 'green' : job.status === 'FAILED' ? 'red' : 'processing'}>
              {job.status}
            </Tag>
            <span style={{ marginLeft: 8 }}>{t('meetingDetail.job')}: {job.job_type}</span>
            {job.error && <Paragraph type="danger">{job.error}</Paragraph>}
          </div>
        )}
      </Card>

      <div className="grid-two">
        <Card
          title={t('meetingDetail.transcript')}
          className="panel detail-scroll-card"
          extra={(
            <Button size="small" onClick={() => setShowTranscriptRaw((v) => !v)}>
              {showTranscriptRaw ? t('common.hideRaw') : t('common.showRaw')}
            </Button>
          )}
        >
          <Paragraph style={{ whiteSpace: 'pre-wrap' }}>
            {showTranscriptRaw ? (transcript?.raw_text || t('meetingDetail.noTranscript')) : transcriptText}
          </Paragraph>
        </Card>

        <Card
          title={t('meetingDetail.standardSummary')}
          className="panel detail-scroll-card"
          extra={(
            <Button size="small" onClick={() => setShowSummaryRaw((v) => !v)}>
              {showSummaryRaw ? t('common.hideRaw') : t('common.showRaw')}
            </Button>
          )}
        >
          {!summary ? (
            <Paragraph>{t('meetingDetail.noSummary')}</Paragraph>
          ) : showSummaryRaw ? (
            <Paragraph style={{ whiteSpace: 'pre-wrap' }}>{summaryRawText}</Paragraph>
          ) : (
            <>
              <Paragraph>
                <strong>{t('meetingDetail.executiveSummary')}: </strong>
                {summary.executive_summary || t('common.unknown')}
              </Paragraph>
              <Divider />
              <Paragraph><strong>{t('meetingDetail.meetingTitle')}: </strong>{summary.meeting_info?.title || t('common.unknown')}</Paragraph>
              <Paragraph><strong>{t('meetingDetail.meetingDate')}: </strong>{summary.meeting_info?.date || t('common.unknown')}</Paragraph>
              <Paragraph><strong>{t('meetingDetail.host')}: </strong>{summary.meeting_info?.host || t('common.unknown')}</Paragraph>
              <Paragraph><strong>{t('meetingDetail.attendees')}: </strong>{(summary.meeting_info?.attendees || []).join(listSeparator) || t('common.unknown')}</Paragraph>
              <Divider />
              {(summary.discussions || []).map((d, idx) => (
                <div key={`${d?.topic || 'discussion'}-${idx}`}>
                  <Paragraph><strong>{t('meetingDetail.discussionTopic')}: </strong>{d?.topic || t('common.unknown')}</Paragraph>
                  <Paragraph><strong>{t('meetingDetail.discussionContext')}: </strong>{d?.context || t('common.unknown')}</Paragraph>
                  <Paragraph>
                    <strong>{t('meetingDetail.discussionPoints')}: </strong>
                    {(d?.points || [])
                      .map((p) => `${p?.speaker || t('meetingDetail.defaultSpeaker')}: ${p?.content || ''}`)
                      .join(listSeparator) || t('common.unknown')}
                  </Paragraph>
                  <Paragraph><strong>{t('meetingDetail.discussionConclusion')}: </strong>{d?.conclusion || t('common.unknown')}</Paragraph>
                  <Divider />
                </div>
              ))}
              <Paragraph><strong>{t('meetingDetail.decisions')}: </strong>{(summary.decisions || []).join(listSeparator) || t('common.unknown')}</Paragraph>
              <Paragraph>
                <strong>{t('meetingDetail.actionItems')}: </strong>
                {(summary.action_items || [])
                  .map((a) => `${a.task} (${a.owner || t('meetingDetail.defaultSpeaker')}${a.deadline ? ` / ${a.deadline}` : ''})`)
                  .join(listSeparator) || t('common.unknown')}
              </Paragraph>
              <Paragraph>
                <strong>{t('meetingDetail.nextSteps')}: </strong>
                {(summary.next_steps || [])
                  .join(listSeparator) || t('common.unknown')}
              </Paragraph>
            </>
          )}
        </Card>
      </div>
    </Space>
  )
}

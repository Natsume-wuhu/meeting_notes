import { useEffect, useState } from 'react'
import { Form, Input, Modal, Select } from 'antd'
import api from '../api'
import { useI18n } from '../i18n/I18nProvider'

export default function CreateMeetingModal({ open, onClose, onCreated }) {
  const { t } = useI18n()
  const [form] = Form.useForm()
  const [submitting, setSubmitting] = useState(false)
  const [meetingTypes, setMeetingTypes] = useState([])
  const [defaultType, setDefaultType] = useState('general')

  useEffect(() => {
    if (!open) form.resetFields()
  }, [open, form])

  useEffect(() => {
    if (!open) return
    const loadMeetingTypes = async () => {
      try {
        const resp = await api.get('/config/meeting-types')
        const items = resp.data?.items || []
        const fallbackType = resp.data?.default_type || 'general'
        setMeetingTypes(items)
        setDefaultType(fallbackType)
        form.setFieldValue('meeting_type', fallbackType)
      } catch {
        const fallback = [
          { id: 'general', label: t('meetingTypes.general') },
          { id: 'project_sync', label: t('meetingTypes.projectSync') },
          { id: 'retrospective', label: t('meetingTypes.retrospective') },
          { id: 'interview', label: t('meetingTypes.interview') },
        ]
        setMeetingTypes(fallback)
        setDefaultType('general')
        form.setFieldValue('meeting_type', 'general')
      }
    }
    loadMeetingTypes()
  }, [open, form, t])

  const submit = async () => {
    const values = await form.validateFields()
    setSubmitting(true)
    try {
      const participants = (values.participants || '')
        .split(',')
        .map((v) => v.trim())
        .filter(Boolean)
      await api.post('/meetings', {
        title: values.title,
        meeting_type: values.meeting_type || defaultType || 'general',
        participants,
      })
      onCreated()
      onClose()
    } finally {
      setSubmitting(false)
    }
  }

  const meetingTypeLabels = {
    general: t('meetingTypes.general'),
    project_sync: t('meetingTypes.projectSync'),
    retrospective: t('meetingTypes.retrospective'),
    interview: t('meetingTypes.interview'),
  }

  return (
    <Modal title={t('createMeetingModal.title')} open={open} onCancel={onClose} onOk={submit} confirmLoading={submitting} okText={t('common.create')}>
      <Form form={form} layout="vertical">
        <Form.Item label={t('createMeetingModal.meetingTitle')} name="title" rules={[{ required: true, message: t('createMeetingModal.meetingTitleRequired') }]}>
          <Input placeholder={t('createMeetingModal.meetingTitlePlaceholder')} />
        </Form.Item>
        <Form.Item label={t('createMeetingModal.meetingType')} name="meeting_type" initialValue={defaultType}>
          <Select
            placeholder={t('createMeetingModal.meetingTypePlaceholder')}
            options={(meetingTypes || []).map((item) => ({
              value: item.id,
              label: meetingTypeLabels[item.id] || item.label || item.id,
            }))}
          />
        </Form.Item>
        <Form.Item label={t('createMeetingModal.participants')} name="participants">
          <Input placeholder={t('createMeetingModal.participantsPlaceholder')} />
        </Form.Item>
      </Form>
    </Modal>
  )
}


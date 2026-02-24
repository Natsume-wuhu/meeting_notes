import { useEffect, useState } from 'react'
import { Form, Input, Modal } from 'antd'
import api from '../api'
import { useI18n } from '../i18n/I18nProvider'

export default function CreateMeetingModal({ open, onClose, onCreated }) {
  const { t } = useI18n()
  const [form] = Form.useForm()
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (!open) form.resetFields()
  }, [open, form])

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
        participants,
      })
      onCreated()
      onClose()
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Modal title={t('createMeetingModal.title')} open={open} onCancel={onClose} onOk={submit} confirmLoading={submitting} okText={t('common.create')}>
      <Form form={form} layout="vertical">
        <Form.Item label={t('createMeetingModal.meetingTitle')} name="title" rules={[{ required: true, message: t('createMeetingModal.meetingTitleRequired') }]}>
          <Input placeholder={t('createMeetingModal.meetingTitlePlaceholder')} />
        </Form.Item>
        <Form.Item label={t('createMeetingModal.participants')} name="participants">
          <Input placeholder={t('createMeetingModal.participantsPlaceholder')} />
        </Form.Item>
      </Form>
    </Modal>
  )
}


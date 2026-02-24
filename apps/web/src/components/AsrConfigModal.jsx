import { useEffect, useMemo, useState } from 'react'
import { Alert, Form, Input, Modal, Select, message } from 'antd'
import api from '../api'
import { useI18n } from '../i18n/I18nProvider'

export default function AsrConfigModal({ open, onClose, onSaved }) {
  const { t } = useI18n()
  const [form] = Form.useForm()
  const [loading, setLoading] = useState(false)
  const engine = Form.useWatch('asr_engine', form)

  const engineOptions = useMemo(
    () => [
      { label: t('asrConfig.volcengine'), value: 'volcengine' },
      { label: t('asrConfig.openaiCompatible'), value: 'openai_compatible' },
    ],
    [t]
  )

  useEffect(() => {
    if (!open) return
    const load = async () => {
      setLoading(true)
      try {
        const resp = await api.get('/config/asr')
        form.setFieldsValue(resp.data)
      } catch {
        message.error(t('asrConfig.loadFailed'))
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [open, form, t])

  const handleOk = async () => {
    try {
      const values = await form.validateFields()
      setLoading(true)
      await api.put('/config/asr', values)
      message.success(t('asrConfig.updateSuccess'))
      onSaved?.()
      onClose()
    } catch (err) {
      if (err?.errorFields) return
      message.error(t('asrConfig.updateFailed'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <Modal
      title={t('asrConfig.title')}
      open={open}
      onCancel={onClose}
      onOk={handleOk}
      okText={t('common.save')}
      confirmLoading={loading}
      destroyOnClose
    >
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
        message={t('asrConfig.runtimeNotice')}
      />
      <Form form={form} layout="vertical" initialValues={{ asr_engine: 'openai_compatible' }}>
        <Form.Item label={t('asrConfig.engine')} name="asr_engine" rules={[{ required: true }]}>
          <Select options={engineOptions} />
        </Form.Item>

        {engine === 'volcengine' ? (
          <>
            <Form.Item label={t('asrConfig.volcSubmitUrl')} name="volc_submit_url">
              <Input placeholder="https://openspeech.bytedance.com/api/v3/auc/bigmodel/submit" />
            </Form.Item>
            <Form.Item label={t('asrConfig.volcQueryUrl')} name="volc_query_url">
              <Input placeholder="https://openspeech.bytedance.com/api/v3/auc/bigmodel/query" />
            </Form.Item>
            <Form.Item label={t('asrConfig.volcAppKey')} name="volc_app_key">
              <Input />
            </Form.Item>
            <Form.Item label={t('asrConfig.volcAccessKey')} name="volc_access_key">
              <Input.Password />
            </Form.Item>
            <Form.Item label={t('asrConfig.volcResourceId')} name="volc_resource_id">
              <Input placeholder="volc.bigasr.auc" />
            </Form.Item>
            <Form.Item label={t('asrConfig.volcAudioUrlTemplate')} name="volc_audio_url_template">
              <Input placeholder="https://example.com/audio/{filename}" />
            </Form.Item>
          </>
        ) : (
          <>
            <Form.Item
              label={t('asrConfig.openaiAsrUrl')}
              name="openai_asr_url"
              rules={[{ required: true, message: t('asrConfig.openaiAsrUrlRequired') }]}
            >
              <Input placeholder="https://api.example.com/v1/audio/transcriptions" />
            </Form.Item>
            <Form.Item label={t('asrConfig.openaiAsrApiKey')} name="openai_asr_api_key">
              <Input.Password />
            </Form.Item>
          </>
        )}
      </Form>
    </Modal>
  )
}


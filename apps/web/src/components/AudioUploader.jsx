import { Upload, Button, message } from 'antd'
import { UploadOutlined } from '@ant-design/icons'
import api from '../api'
import { useI18n } from '../i18n/I18nProvider'

export default function AudioUploader({ meetingId, onUploaded }) {
  const { t } = useI18n()

  const props = {
    name: 'file',
    multiple: false,
    customRequest: async ({ file, onSuccess, onError }) => {
      try {
        const formData = new FormData()
        formData.append('file', file)
        await api.post(`/meetings/${meetingId}/audio`, formData)
        message.success(t('audioUploader.uploadSuccess'))
        onSuccess({}, file)
        onUploaded?.()
      } catch (e) {
        message.error(t('audioUploader.uploadFailed'))
        onError?.(e)
      }
    },
  }

  return (
    <Upload {...props} accept="audio/*" showUploadList={false}>
      <Button icon={<UploadOutlined />}>{t('audioUploader.button')}</Button>
    </Upload>
  )
}


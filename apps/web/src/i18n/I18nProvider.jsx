import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { ConfigProvider } from 'antd'
import enUS from 'antd/locale/en_US'
import zhCN from 'antd/locale/zh_CN'
import { messages } from './messages'

const I18nContext = createContext(null)
const STORAGE_KEY = 'meeting_notes_lang'

function detectInitialLanguage() {
  const saved = window.localStorage.getItem(STORAGE_KEY)
  if (saved === 'en' || saved === 'zh') return saved
  return navigator.language?.toLowerCase().startsWith('zh') ? 'zh' : 'en'
}

function formatText(template, vars = {}) {
  return template.replace(/\{(\w+)\}/g, (_, key) => `${vars[key] ?? ''}`)
}

function resolveMessage(dict, key) {
  return key.split('.').reduce((obj, part) => obj?.[part], dict)
}

export function I18nProvider({ children }) {
  const [language, setLanguage] = useState(detectInitialLanguage)

  useEffect(() => {
    document.documentElement.lang = language === 'zh' ? 'zh-CN' : 'en'
  }, [language])

  const contextValue = useMemo(() => {
    const t = (key, vars) => {
      const dict = messages[language] || messages.en
      const template = resolveMessage(dict, key) ?? resolveMessage(messages.en, key) ?? key
      return typeof template === 'string' ? formatText(template, vars) : key
    }

    const changeLanguage = (nextLang) => {
      setLanguage(nextLang)
      window.localStorage.setItem(STORAGE_KEY, nextLang)
      document.documentElement.lang = nextLang === 'zh' ? 'zh-CN' : 'en'
    }

    return {
      language,
      setLanguage: changeLanguage,
      t,
      isZh: language === 'zh',
    }
  }, [language])

  const locale = language === 'zh' ? zhCN : enUS

  return (
    <I18nContext.Provider value={contextValue}>
      <ConfigProvider locale={locale}>{children}</ConfigProvider>
    </I18nContext.Provider>
  )
}

export function useI18n() {
  const context = useContext(I18nContext)
  if (!context) {
    throw new Error('useI18n must be used within I18nProvider')
  }
  return context
}

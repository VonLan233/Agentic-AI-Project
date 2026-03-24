import { useState } from 'react'
import { Download, X, FileType } from 'lucide-react'
import { exportDocument } from '../api'
import { useTranslation } from '../i18n.jsx'

const FORMAT_OPTIONS_KEYS = [
  { value: 'markdown', labelKey: 'export.markdown' },
  { value: 'word', labelKey: 'export.word' },
  { value: 'pdf', labelKey: 'export.pdf' },
]

const TYPE_OPTIONS_KEYS = [
  { value: 'full', labelKey: 'export.fullReport' },
  { value: 'summary', labelKey: 'export.reqOnly' },
]

const LANGUAGE_OPTIONS_KEYS = [
  { value: 'en', labelKey: 'export.langEn' },
  { value: 'zh', labelKey: 'export.langZh' },
  { value: 'ms', labelKey: 'export.langMs' },
  { value: 'auto', labelKey: 'export.langAuto' },
]

export default function ExportDialog({ sessionId, onClose }) {
  const { t } = useTranslation()
  const [format, setFormat] = useState('markdown')
  const [type, setType] = useState('full')
  const [language, setLanguage] = useState('auto')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleExport = async () => {
    setLoading(true)
    setError(null)
    try {
      await exportDocument(sessionId, { format, type, language })
      onClose()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="export-overlay" onClick={onClose}>
      <div className="export-dialog" onClick={e => e.stopPropagation()}>
        <div className="export-header">
          <h3>{t('export.title')}</h3>
          <button className="icon-btn" onClick={onClose}><X size={18} /></button>
        </div>

        <div className="export-body">
          {/* Format */}
          <div className="export-section">
            <label>{t('export.format')}</label>
            <div className="export-options">
              {FORMAT_OPTIONS_KEYS.map(opt => (
                <button
                  key={opt.value}
                  className={`export-option ${format === opt.value ? 'active' : ''}`}
                  onClick={() => setFormat(opt.value)}
                >
                  <FileType size={16} />
                  {t(opt.labelKey)}
                </button>
              ))}
            </div>
          </div>

          {/* Type */}
          <div className="export-section">
            <label>{t('export.reportType')}</label>
            <div className="export-options">
              {TYPE_OPTIONS_KEYS.map(opt => (
                <button
                  key={opt.value}
                  className={`export-option ${type === opt.value ? 'active' : ''}`}
                  onClick={() => setType(opt.value)}
                >
                  {t(opt.labelKey)}
                </button>
              ))}
            </div>
          </div>

          {/* Language */}
          <div className="export-section">
            <label>{t('export.language')}</label>
            <div className="export-options">
              {LANGUAGE_OPTIONS_KEYS.map(opt => (
                <button
                  key={opt.value}
                  className={`export-option ${language === opt.value ? 'active' : ''}`}
                  onClick={() => setLanguage(opt.value)}
                >
                  {t(opt.labelKey)}
                </button>
              ))}
            </div>
          </div>

          {error && (
            <div style={{ color: 'var(--error)', fontSize: '13px', marginTop: '8px' }}>
              {t('export.failed')} {error}
            </div>
          )}
        </div>

        <div className="export-footer">
          <button className="export-cancel-btn" onClick={onClose}>{t('export.cancel')}</button>
          <button className="export-download-btn" onClick={handleExport} disabled={loading}>
            <Download size={14} />
            {loading ? t('export.exporting') : t('export.download')}
          </button>
        </div>
      </div>
    </div>
  )
}

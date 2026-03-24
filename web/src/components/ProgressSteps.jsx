import { Check } from 'lucide-react'
import { useTranslation } from '../i18n.jsx'

const WORKFLOW_STEPS = [
  { key: 'input_router' },
  { key: 'language_detect' },
  { key: 'req_splitter' },
  { key: 'req_structurer' },
  { key: 'req_classifier' },
  { key: 'quality_checks' },
  { key: 'quality_merge' },
  { key: 'question_generate' },
  { key: 'doc_generate' },
  { key: 'translate_output' },
]

const QUALITY_NODES = ['ambiguity_check', 'conflict_check', 'completeness_check']

export default function ProgressSteps({ completedNodes, activeNode, nodeDetails = {} }) {
  const { t } = useTranslation()

  const getStatus = (step) => {
    if (step.key === 'quality_checks') {
      const allDone = QUALITY_NODES.every(n => completedNodes.includes(n))
      if (allDone) return 'completed'
      if (QUALITY_NODES.some(n => completedNodes.includes(n) || n === activeNode)) return 'active'
      return 'pending'
    }
    if (completedNodes.includes(step.key)) return 'completed'
    if (step.key === activeNode) return 'active'
    return 'pending'
  }

  const getDetail = (step) => {
    if (step.key === 'quality_checks') {
      const details = QUALITY_NODES.map(n => nodeDetails[n]).filter(Boolean)
      return details.length > 0 ? details.join(' · ') : null
    }
    return nodeDetails[step.key] || null
  }

  return (
    <div className="progress-bar">
      {WORKFLOW_STEPS.map((step) => {
        const status = getStatus(step)
        const detail = getDetail(step)
        return (
          <div key={step.key} className={`progress-step ${status}`}>
            <div className={`step-dot ${status}`}>
              {status === 'completed' && <Check size={12} />}
            </div>
            <div className="step-text-group">
              <span>{t(`step.${step.key}`)}</span>
              {detail && status !== 'pending' && (
                <span className="step-detail">{detail}</span>
              )}
            </div>
          </div>
        )
      })}
    </div>
  )
}

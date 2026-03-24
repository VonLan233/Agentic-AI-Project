import { useState, useCallback, useEffect } from 'react'
import { FileText, ListChecks, AlertTriangle, Brain, BarChart3, Download, HelpCircle, Pencil } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { updateQuestionStatus } from '../api'
import { useTranslation } from '../i18n.jsx'
import ScoreRing from './ScoreRing'
import RequirementEditor from './RequirementEditor'
import ExportDialog from './ExportDialog'

function getScoreLabel(score, t) {
  const pct = score * 100
  if (pct >= 90) return { text: t('score.excellent'), color: 'var(--emerald-600)' }
  if (pct >= 75) return { text: t('score.good'), color: 'var(--emerald-400)' }
  if (pct >= 50) return { text: t('score.needsImprovement'), color: 'var(--warning)' }
  return { text: t('score.poor'), color: 'var(--error)' }
}

function getScoreDesc(score, t) {
  if (score >= 0.9) return t('score.descExcellent')
  if (score >= 0.75) return t('score.descGood')
  if (score >= 0.5) return t('score.descNeedsImprovement')
  return t('score.descPoor')
}

function SummaryTab({ data, issues, onSwitchTab }) {
  const { t } = useTranslation()
  const reqs = data.requirements || []
  const score = data.quality_score || 0
  const label = getScoreLabel(score, t)

  const functional = reqs.filter(r => r.type === 'functional').length
  const nonFunctional = reqs.filter(r => r.type !== 'functional').length

  const byPriority = {}
  reqs.forEach(r => {
    byPriority[r.priority] = (byPriority[r.priority] || 0) + 1
  })
  const priorityOrder = ['critical', 'high', 'medium', 'low']

  const errors = issues.filter(i => i.severity === 'error')
  const topErrors = errors.slice(0, 10)
  const remainingErrors = errors.length - topErrors.length

  const conflicts = issues.filter(i => i.issue_type === 'conflict')

  return (
    <div className="summary-tab">
      <div className="summary-card">
        <div className="summary-score-line">
          <span className="summary-score-pct" style={{ color: label.color }}>
            {Math.round(score * 100)}%
          </span>
          <span className="summary-score-label" style={{ color: label.color }}>
            {label.text}
          </span>
        </div>
        <p className="summary-score-desc">{getScoreDesc(score, t)}</p>
      </div>

      <div className="summary-card">
        <div className="summary-section-title">{t('summary.overview')}</div>
        <div className="summary-stats-grid">
          <div className="summary-stat">
            <div className="summary-stat-value">{reqs.length}</div>
            <div className="summary-stat-label">{t('summary.total')}</div>
          </div>
          <div className="summary-stat">
            <div className="summary-stat-value" style={{ color: 'var(--emerald-600)' }}>{functional}</div>
            <div className="summary-stat-label">{t('summary.functional')}</div>
          </div>
          <div className="summary-stat">
            <div className="summary-stat-value" style={{ color: '#7c3aed' }}>{nonFunctional}</div>
            <div className="summary-stat-label">{t('summary.nonFunctional')}</div>
          </div>
        </div>
        {priorityOrder.some(p => byPriority[p]) && (
          <div className="summary-priority-bar">
            {priorityOrder.map(p => byPriority[p] ? (
              <span key={p} className={`badge badge-priority-${p}`}>
                {p}: {byPriority[p]}
              </span>
            ) : null)}
          </div>
        )}
      </div>

      {topErrors.length > 0 && (
        <div className="summary-card">
          <div className="summary-section-title" style={{ color: 'var(--error)' }}>
            {t('summary.topIssues')} ({errors.length})
          </div>
          <div className="summary-issues-list">
            {topErrors.map((issue, i) => (
              <div key={i} className="summary-issue-row">
                <span className="req-id">{issue.req_id}</span>
                <span className="summary-issue-desc">{issue.description}</span>
                {issue.suggestion && (
                  <span className="summary-issue-suggestion">&rarr; {issue.suggestion}</span>
                )}
              </div>
            ))}
          </div>
          {remainingErrors > 0 && (
            <button className="summary-more-link" onClick={() => onSwitchTab('issues')}>
              +{remainingErrors} {t('summary.moreIssues')}
            </button>
          )}
        </div>
      )}

      {conflicts.length > 0 && (
        <div className="summary-card summary-card-conflict">
          <div className="summary-section-title" style={{ color: 'var(--warning)' }}>
            {t('summary.conflicts')} ({conflicts.length})
          </div>
          <div className="summary-issues-list">
            {conflicts.map((c, i) => (
              <div key={i} className="summary-issue-row">
                <span className="req-id">{c.req_id}</span>
                <span className="summary-issue-desc">{c.description}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {errors.length === 0 && conflicts.length === 0 && (
        <div className="summary-card" style={{ textAlign: 'center', color: 'var(--emerald-600)' }}>
          {t('results.noCritical')}
        </div>
      )}
    </div>
  )
}

function RequirementCard({ req, issues, t }) {
  const reqIssues = issues.filter(i => i.req_id === req.req_id)

  return (
    <div className="req-card">
      <div className="req-card-head">
        <span className="req-id">{req.req_id}</span>
        <div className="req-badges">
          <span className={`badge badge-priority-${req.priority}`}>{req.priority}</span>
          <span className={`badge badge-type-${req.type}`}>
            {req.type === 'functional' ? t('summary.functional') : t('summary.nonFunctional')}
          </span>
          {req.category && (
            <span className="badge" style={{ background: 'var(--sand-100)', color: 'var(--sand-600)' }}>
              {req.category}
            </span>
          )}
        </div>
      </div>

      <div className="req-title">{req.title}</div>
      <div className="req-desc">{req.description}</div>

      {req.acceptance_criteria?.length > 0 && (
        <div className="req-criteria">
          <div className="req-criteria-title">{t('req.acceptanceCriteria')}</div>
          <ul>
            {req.acceptance_criteria.map((c, i) => (
              <li key={i}>{c}</li>
            ))}
          </ul>
        </div>
      )}

      {reqIssues.length > 0 && (
        <div className="issues-section">
          {reqIssues.map((issue, i) => (
            <div key={i} className={`issue-item ${issue.severity}`}>
              <span className={`issue-severity ${issue.severity}`}>
                {issue.severity === 'error' ? t('severity.error') : issue.severity === 'warning' ? t('severity.warning') : t('severity.info')}
              </span>
              <div>
                <div className="issue-text">{issue.description}</div>
                {issue.suggestion && (
                  <div className="issue-suggestion">{issue.suggestion}</div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default function ResultsView({ data }) {
  const { t, language } = useTranslation()
  const [tab, setTab] = useState('summary')
  const [editMode, setEditMode] = useState(false)
  const [showExport, setShowExport] = useState(false)

  // Get language-specific data from pre-computed translations (instant, no API call)
  const langData = data.translations?.[language] || data.translations?.en || null
  const displayReqs = langData?.requirements || data.requirements || []
  const displayIssues = langData?.issues
    || data.quality_report?.all_issues
    || (data.quality_report?.issues_by_requirement
      ? Object.values(data.quality_report.issues_by_requirement).flat()
      : [])
  const displayDocument = langData?.document || data.document

  const issues = Array.isArray(displayIssues) ? displayIssues : []
  const report = data.quality_report || {}
  const thinkingLog = data.thinking_log || []

  // Local state for editable data
  const [questionsState, setQuestionsState] = useState(
    langData?.questions || data.supplementary_questions || []
  )
  const [editedRequirements, setEditedRequirements] = useState(displayReqs)

  // Update local state when language changes (instant switch from pre-computed translations)
  useEffect(() => {
    const ld = data.translations?.[language] || data.translations?.en || null
    setEditedRequirements(ld?.requirements || data.requirements || [])
    setQuestionsState(ld?.questions || data.supplementary_questions || [])
  }, [language, data])

  const handleRequirementsChange = useCallback((reqs) => {
    setEditedRequirements(reqs)
  }, [])

  return (
    <div className="results-container">
      {/* Score Header */}
      <div className="score-header">
        <ScoreRing score={data.quality_score || 0} />
        <div className="score-info">
          <h3>{t('results.analysisComplete')}</h3>
          <div className="score-meta">
            <span>
              <ListChecks size={14} />
              {data.total_requirements || data.requirements?.length || 0} {t('results.requirements')}
            </span>
            <span>
              <AlertTriangle size={14} />
              {report.total_issues || issues.length || 0} {t('results.issues')}
            </span>
            <span>
              <FileText size={14} />
              {t('results.score')} {Math.round((data.quality_score || 0) * 100)}%
            </span>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="result-tabs">
        <button
          className={`result-tab ${tab === 'summary' ? 'active' : ''}`}
          onClick={() => setTab('summary')}
        >
          <BarChart3 size={13} style={{ marginRight: 4, verticalAlign: -2 }} />
          {t('results.tabSummary')}
        </button>
        <button
          className={`result-tab ${tab === 'requirements' ? 'active' : ''}`}
          onClick={() => setTab('requirements')}
        >
          {t('results.tabRequirements')} ({editedRequirements.length})
        </button>
        <button
          className={`result-tab ${tab === 'issues' ? 'active' : ''}`}
          onClick={() => setTab('issues')}
        >
          {t('results.tabIssues')} ({issues.length})
        </button>
        {questionsState.length > 0 && (
          <button
            className={`result-tab ${tab === 'questions' ? 'active' : ''}`}
            onClick={() => setTab('questions')}
          >
            <HelpCircle size={13} style={{ marginRight: 4, verticalAlign: -2 }} />
            {t('results.tabQuestions')} ({questionsState.length})
          </button>
        )}
        {data.original_transcript && (
          <button
            className={`result-tab ${tab === 'transcript' ? 'active' : ''}`}
            onClick={() => setTab('transcript')}
          >
            {t('results.tabTranscript')}
          </button>
        )}
        <button
          className={`result-tab ${tab === 'document' ? 'active' : ''}`}
          onClick={() => setTab('document')}
        >
          {t('results.tabDocument')}
        </button>
        {thinkingLog.length > 0 && (
          <button
            className={`result-tab ${tab === 'thinking' ? 'active' : ''}`}
            onClick={() => setTab('thinking')}
          >
            <Brain size={13} style={{ marginRight: 4, verticalAlign: -2 }} />
            {t('results.tabThinking')} ({thinkingLog.length})
          </button>
        )}
      </div>

      {/* Summary Tab */}
      {tab === 'summary' && (
        <SummaryTab data={data} issues={issues} onSwitchTab={setTab} />
      )}

      {/* Requirements Tab */}
      {tab === 'requirements' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: '12px' }}>
            <button
              className={`edit-mode-btn ${editMode ? 'active' : ''}`}
              onClick={() => {
                if (editMode) {
                  const order = { critical: 0, high: 1, medium: 2, low: 3 }
                  setEditedRequirements(prev =>
                    [...prev].sort((a, b) => {
                      const pa = order[a.priority] ?? 4
                      const pb = order[b.priority] ?? 4
                      return pa !== pb ? pa - pb : (a.req_id || '').localeCompare(b.req_id || '', undefined, { numeric: true })
                    })
                  )
                }
                setEditMode(!editMode)
              }}
            >
              <Pencil size={14} />
              {editMode ? t('results.viewMode') : t('results.editMode')}
            </button>
          </div>
          {editMode ? (
            <RequirementEditor
              requirements={editedRequirements}
              sessionId={data.session_id}
              issues={issues}
              onRequirementsChange={handleRequirementsChange}
            />
          ) : (
            <div className="req-cards">
              {editedRequirements.map((req) => (
                <RequirementCard key={req.req_id} req={req} issues={issues} t={t} />
              ))}
            </div>
          )}
        </div>
      )}

      {/* Issues Tab */}
      {tab === 'issues' && (
        <div className="req-cards">
          {issues.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '40px', color: 'var(--sand-400)' }}>
              {t('results.noIssues')}
            </div>
          ) : (
            issues.map((issue, i) => (
              <div key={i} className={`issue-item ${issue.severity}`} style={{ background: 'var(--card-bg, white)', border: '1px solid var(--sand-200)', borderRadius: 'var(--radius-md)', padding: '16px' }}>
                <div>
                  <div style={{ display: 'flex', gap: '8px', marginBottom: '8px', alignItems: 'center' }}>
                    <span className="req-id">{issue.req_id}</span>
                    <span className={`issue-severity ${issue.severity}`}>{issue.severity}</span>
                    <span className="badge" style={{ background: 'var(--sand-100)', color: 'var(--sand-600)' }}>
                      {issue.issue_type}
                    </span>
                  </div>
                  <div className="issue-text">{issue.description}</div>
                  {issue.suggestion && (
                    <div className="issue-suggestion">{issue.suggestion}</div>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* Questions Tab — uses questionsState for re-render on checkbox */}
      {tab === 'questions' && (
        <div className="req-cards">
          {questionsState.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '40px', color: 'var(--sand-400)' }}>
              {t('results.noQuestions')}
            </div>
          ) : (
            (() => {
              const grouped = {}
              questionsState.forEach(q => {
                const rid = q.req_id || 'GENERAL'
                if (!grouped[rid]) grouped[rid] = []
                grouped[rid].push(q)
              })
              return Object.entries(grouped).map(([reqId, qs]) => (
                <div key={reqId} style={{ background: 'var(--card-bg, white)', border: '1px solid var(--sand-200)', borderRadius: 'var(--radius-md)', padding: '16px', marginBottom: '8px' }}>
                  <div style={{ fontWeight: 600, marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span className="req-id">{reqId}</span>
                  </div>
                  {qs.map((q, i) => (
                    <div key={i} style={{ marginBottom: '12px', paddingLeft: '8px', borderLeft: '3px solid var(--emerald-300)' }}>
                      <div style={{ fontWeight: 500, marginBottom: '4px' }}>
                        <HelpCircle size={14} style={{ marginRight: 6, verticalAlign: -2, color: 'var(--warning)' }} />
                        {q.question}
                      </div>
                      {q.target_defect && (
                        <div style={{ fontSize: '12px', color: 'var(--sand-500)' }}>
                          {t('results.addresses')} {q.target_defect}
                        </div>
                      )}
                      <div style={{ marginTop: '4px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <label style={{ display: 'flex', alignItems: 'center', gap: '4px', cursor: 'pointer', fontSize: '12px' }}>
                          <input
                            type="checkbox"
                            checked={q.status === 'resolved'}
                            onChange={() => {
                              const newStatus = q.status === 'resolved' ? 'open' : 'resolved'
                              setQuestionsState(prev =>
                                prev.map(item =>
                                  item === q ? { ...item, status: newStatus } : item
                                )
                              )
                              if (data.session_id) {
                                updateQuestionStatus(data.session_id, reqId, i, newStatus).catch(console.error)
                              }
                            }}
                          />
                          {q.status === 'resolved' ? t('results.resolved') : t('results.markResolved')}
                        </label>
                      </div>
                    </div>
                  ))}
                </div>
              ))
            })()
          )}
        </div>
      )}

      {/* Thinking Tab */}
      {tab === 'thinking' && (
        <div className="req-cards">
          {thinkingLog.map((entry, i) => (
            <div key={i} className="thinking-card">
              <div className="thinking-node">
                <Brain size={14} />
                <span>{t(`node.${entry.node}`) || entry.node}</span>
              </div>
              <div className="thinking-content">{entry.thinking}</div>
            </div>
          ))}
        </div>
      )}

      {/* Transcript Tab */}
      {tab === 'transcript' && (
        <div className="document-view">
          {data.original_transcript ? (
            <div style={{ whiteSpace: 'pre-wrap', fontFamily: 'inherit', lineHeight: 1.7 }}>
              {data.original_transcript}
            </div>
          ) : (
            <div style={{ textAlign: 'center', padding: '40px', color: 'var(--sand-400)' }}>
              {t('results.noTranscript')}
            </div>
          )}
        </div>
      )}

      {/* Document Tab */}
      {tab === 'document' && (
        <div className="document-view">
          {displayDocument ? (
            <>
              <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: '12px', gap: '8px' }}>
                <button
                  className="download-btn"
                  onClick={() => setShowExport(true)}
                >
                  <Download size={14} />
                  {t('results.export')}
                </button>
              </div>
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {displayDocument}
              </ReactMarkdown>
            </>
          ) : (
            <div style={{ textAlign: 'center', padding: '40px', color: 'var(--sand-400)' }}>
              {t('results.noDocument')}
            </div>
          )}
        </div>
      )}

      {/* Export Dialog */}
      {showExport && (
        <ExportDialog
          sessionId={data.session_id}
          onClose={() => setShowExport(false)}
        />
      )}
    </div>
  )
}

import { useState, useRef, useEffect } from 'react'
import { Trash2, MessageSquare, ChevronDown, ChevronRight } from 'lucide-react'

function InlineEdit({ value, onChange, multiline = false, className = '' }) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(value)
  const inputRef = useRef(null)

  useEffect(() => {
    setDraft(value)
  }, [value])

  useEffect(() => {
    if (editing && inputRef.current) {
      inputRef.current.focus()
      inputRef.current.select?.()
    }
  }, [editing])

  const commit = () => {
    setEditing(false)
    if (draft !== value) {
      onChange(draft)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      commit()
    }
    if (e.key === 'Escape') {
      setDraft(value)
      setEditing(false)
    }
  }

  if (!editing) {
    return (
      <span
        className={`inline-edit-display ${className}`}
        onClick={() => setEditing(true)}
        title="Click to edit"
      >
        {value || <span style={{ color: 'var(--sand-400)', fontStyle: 'italic' }}>Click to edit</span>}
      </span>
    )
  }

  if (multiline) {
    return (
      <textarea
        ref={inputRef}
        className="inline-edit-input"
        value={draft}
        onChange={e => setDraft(e.target.value)}
        onBlur={commit}
        onKeyDown={handleKeyDown}
        rows={3}
      />
    )
  }

  return (
    <input
      ref={inputRef}
      className="inline-edit-input"
      value={draft}
      onChange={e => setDraft(e.target.value)}
      onBlur={commit}
      onKeyDown={handleKeyDown}
    />
  )
}

function SelectEdit({ value, options, onChange }) {
  return (
    <select
      className="inline-edit-select"
      value={value}
      onChange={e => onChange(e.target.value)}
    >
      {options.map(opt => (
        <option key={opt} value={opt}>{opt}</option>
      ))}
    </select>
  )
}

export default function EditableRequirementCard({ req, issues = [], onUpdate, onDelete, onAddComment }) {
  const [showComments, setShowComments] = useState(false)
  const [commentText, setCommentText] = useState('')
  const reqIssues = issues.filter(i => i.req_id === req.req_id)

  const handleFieldChange = (field, value) => {
    onUpdate(req.req_id, { [field]: value })
  }

  const handleCriteriaChange = (idx, value) => {
    const newCriteria = [...(req.acceptance_criteria || [])]
    if (value === '') {
      newCriteria.splice(idx, 1)
    } else {
      newCriteria[idx] = value
    }
    onUpdate(req.req_id, { acceptance_criteria: newCriteria })
  }

  const addCriteria = () => {
    const newCriteria = [...(req.acceptance_criteria || []), 'New criterion']
    onUpdate(req.req_id, { acceptance_criteria: newCriteria })
  }

  const handleAddComment = () => {
    if (commentText.trim()) {
      onAddComment(req.req_id, commentText.trim())
      setCommentText('')
    }
  }

  return (
    <div className="req-card editable-card">
      <div className="req-card-head">
        <span className="req-id">{req.req_id}</span>
        <div className="req-badges">
          <SelectEdit
            value={req.priority || 'medium'}
            options={['critical', 'high', 'medium', 'low']}
            onChange={v => handleFieldChange('priority', v)}
          />
          <SelectEdit
            value={req.type || 'functional'}
            options={['functional', 'non_functional']}
            onChange={v => handleFieldChange('type', v)}
          />
          <InlineEdit
            value={req.category || ''}
            onChange={v => handleFieldChange('category', v)}
            className="badge-edit"
          />
        </div>
        <button
          className="icon-btn delete-btn"
          onClick={() => {
            if (confirm(`Delete ${req.req_id}?`)) onDelete(req.req_id)
          }}
          title="Delete requirement"
        >
          <Trash2 size={14} />
        </button>
      </div>

      <div className="req-title">
        <InlineEdit
          value={req.title || ''}
          onChange={v => handleFieldChange('title', v)}
        />
      </div>

      <div className="req-desc">
        <InlineEdit
          value={req.description || ''}
          onChange={v => handleFieldChange('description', v)}
          multiline
        />
      </div>

      {/* Acceptance Criteria */}
      <div className="req-criteria">
        <div className="req-criteria-title">Acceptance Criteria</div>
        <ul>
          {(req.acceptance_criteria || []).map((c, i) => (
            <li key={i}>
              <InlineEdit
                value={c}
                onChange={v => handleCriteriaChange(i, v)}
              />
            </li>
          ))}
        </ul>
        <button className="add-criteria-btn" onClick={addCriteria}>
          + Add criterion
        </button>
      </div>

      {/* Issues */}
      {reqIssues.length > 0 && (
        <div className="issues-section">
          {reqIssues.map((issue, i) => (
            <div key={i} className={`issue-item ${issue.severity}`}>
              <span className={`issue-severity ${issue.severity}`}>
                {issue.severity === 'error' ? 'Error' : issue.severity === 'warning' ? 'Warn' : 'Info'}
              </span>
              <div>
                <div className="issue-text">{issue.description}</div>
                {issue.suggestion && <div className="issue-suggestion">{issue.suggestion}</div>}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Comments */}
      <div className="comments-section">
        <button
          className="comments-toggle"
          onClick={() => setShowComments(!showComments)}
        >
          {showComments ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
          <MessageSquare size={14} />
          Comments ({(req.comments || []).length})
        </button>
        {showComments && (
          <div className="comments-list">
            {(req.comments || []).map((c, i) => (
              <div key={i} className="comment-item">
                <span className="comment-author">{c.author}</span>
                <span className="comment-text">{c.text}</span>
              </div>
            ))}
            <div className="comment-input-row">
              <input
                value={commentText}
                onChange={e => setCommentText(e.target.value)}
                placeholder="Add a comment..."
                onKeyDown={e => e.key === 'Enter' && handleAddComment()}
              />
              <button onClick={handleAddComment} disabled={!commentText.trim()}>Add</button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

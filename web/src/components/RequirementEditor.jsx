import { useState, useRef, useCallback, useEffect } from 'react'
import { Reorder } from 'framer-motion'
import { Plus, Undo2, Redo2 } from 'lucide-react'
import EditableRequirementCard from './EditableRequirementCard'
import { useTranslation } from '../i18n.jsx'
import {
  updateRequirement,
  addRequirement,
  deleteRequirement,
  reorderRequirements,
  addComment,
} from '../api'

const MAX_UNDO = 50

export default function RequirementEditor({ requirements: initialReqs, sessionId, issues = [], onRequirementsChange }) {
  const { t } = useTranslation()
  const [requirements, setRequirements] = useState(initialReqs || [])
  const undoStackRef = useRef([])
  const redoStackRef = useRef([])
  const saveTimerRef = useRef(null)

  // Keep in sync with parent data changes
  useEffect(() => {
    setRequirements(initialReqs || [])
  }, [initialReqs])

  // Notify parent when requirements change
  useEffect(() => {
    if (onRequirementsChange) {
      onRequirementsChange(requirements)
    }
  }, [requirements, onRequirementsChange])

  const pushUndo = useCallback(() => {
    undoStackRef.current.push(JSON.parse(JSON.stringify(requirements)))
    if (undoStackRef.current.length > MAX_UNDO) {
      undoStackRef.current.shift()
    }
    redoStackRef.current = []
  }, [requirements])

  const [, forceUpdate] = useState(0)

  const undo = useCallback(() => {
    if (undoStackRef.current.length === 0) return
    redoStackRef.current.push(JSON.parse(JSON.stringify(requirements)))
    const prev = undoStackRef.current.pop()
    setRequirements(prev)
    forceUpdate(n => n + 1)
  }, [requirements])

  const redo = useCallback(() => {
    if (redoStackRef.current.length === 0) return
    undoStackRef.current.push(JSON.parse(JSON.stringify(requirements)))
    const next = redoStackRef.current.pop()
    setRequirements(next)
    forceUpdate(n => n + 1)
  }, [requirements])

  // Debounced auto-save for reorder
  const debouncedReorder = useCallback((newReqs) => {
    if (saveTimerRef.current) clearTimeout(saveTimerRef.current)
    saveTimerRef.current = setTimeout(() => {
      if (sessionId) {
        reorderRequirements(sessionId, newReqs.map(r => r.req_id)).catch(console.error)
      }
    }, 3000)
  }, [sessionId])

  const handleReorder = (newReqs) => {
    pushUndo()
    setRequirements(newReqs)
    debouncedReorder(newReqs)
  }

  const handleUpdate = useCallback(async (reqId, updates) => {
    pushUndo()
    setRequirements(prev =>
      prev.map(r => r.req_id === reqId ? { ...r, ...updates } : r)
    )
    if (sessionId) {
      try {
        await updateRequirement(sessionId, reqId, updates)
      } catch (err) {
        console.error('Failed to save update:', err)
      }
    }
  }, [sessionId, pushUndo])

  const handleAdd = useCallback(async () => {
    pushUndo()
    if (sessionId) {
      try {
        const newReq = await addRequirement(sessionId, {
          title: t('editor.newRequirement'),
          description: '',
          type: 'functional',
          priority: 'medium',
        })
        setRequirements(prev => [newReq, ...prev])
      } catch (err) {
        console.error('Failed to add requirement:', err)
      }
    } else {
      // Fallback for no session
      const maxNum = requirements.reduce((max, r) => {
        const n = parseInt(r.req_id?.split('-')[1] || '0')
        return n > max ? n : max
      }, 0)
      setRequirements(prev => [{
        req_id: `REQ-${String(maxNum + 1).padStart(3, '0')}`,
        title: t('editor.newRequirement'),
        description: '',
        type: 'functional',
        priority: 'medium',
        acceptance_criteria: [],
      }, ...prev])
    }
  }, [sessionId, pushUndo, requirements, t])

  const handleDelete = useCallback(async (reqId) => {
    pushUndo()
    setRequirements(prev => prev.filter(r => r.req_id !== reqId))
    if (sessionId) {
      try {
        await deleteRequirement(sessionId, reqId)
      } catch (err) {
        console.error('Failed to delete requirement:', err)
      }
    }
  }, [sessionId, pushUndo])

  const handleAddComment = useCallback(async (reqId, text) => {
    if (sessionId) {
      try {
        const comment = await addComment(sessionId, reqId, text)
        setRequirements(prev =>
          prev.map(r =>
            r.req_id === reqId
              ? { ...r, comments: [...(r.comments || []), comment] }
              : r
          )
        )
      } catch (err) {
        console.error('Failed to add comment:', err)
      }
    }
  }, [sessionId])

  return (
    <div className="requirement-editor">
      <div className="editor-toolbar">
        <button
          className="icon-btn"
          onClick={undo}
          disabled={undoStackRef.current.length === 0}
          title={t('editor.undo')}
        >
          <Undo2 size={16} />
        </button>
        <button
          className="icon-btn"
          onClick={redo}
          disabled={redoStackRef.current.length === 0}
          title={t('editor.redo')}
        >
          <Redo2 size={16} />
        </button>
        <button className="add-req-btn" onClick={handleAdd}>
          <Plus size={14} />
          {t('editor.addRequirement')}
        </button>
      </div>

      <Reorder.Group
        axis="y"
        values={requirements}
        onReorder={handleReorder}
        className="req-cards"
        style={{ listStyle: 'none', padding: 0 }}
      >
        {requirements.map(req => (
          <Reorder.Item
            key={req.req_id}
            value={req}
            style={{ cursor: 'grab' }}
          >
            <EditableRequirementCard
              req={req}
              issues={issues}
              onUpdate={handleUpdate}
              onDelete={handleDelete}
              onAddComment={handleAddComment}
            />
          </Reorder.Item>
        ))}
      </Reorder.Group>
    </div>
  )
}

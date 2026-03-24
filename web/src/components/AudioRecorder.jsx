import { useState, useRef, useEffect, useCallback } from 'react'
import { Mic, MicOff, Square, Pause, Play } from 'lucide-react'

export default function AudioRecorder({ onRecordingComplete, disabled }) {
  const [state, setState] = useState('idle') // idle | recording | paused
  const [elapsed, setElapsed] = useState(0)
  const mediaRecorderRef = useRef(null)
  const chunksRef = useRef([])
  const timerRef = useRef(null)
  const streamRef = useRef(null)

  const formatTime = (seconds) => {
    const m = Math.floor(seconds / 60).toString().padStart(2, '0')
    const s = (seconds % 60).toString().padStart(2, '0')
    return `${m}:${s}`
  }

  const cleanup = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current)
      timerRef.current = null
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(t => t.stop())
      streamRef.current = null
    }
    mediaRecorderRef.current = null
    chunksRef.current = []
  }, [])

  useEffect(() => {
    return cleanup
  }, [cleanup])

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current = stream

      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : 'audio/webm'
      const recorder = new MediaRecorder(stream, { mimeType })
      mediaRecorderRef.current = recorder
      chunksRef.current = []

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data)
      }

      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: mimeType })
        const file = new File([blob], 'recording.webm', { type: mimeType })
        onRecordingComplete?.(file)
        cleanup()
      }

      recorder.start(1000) // collect data every second
      setState('recording')
      setElapsed(0)
      timerRef.current = setInterval(() => setElapsed(prev => prev + 1), 1000)
    } catch (err) {
      console.error('Microphone access denied:', err)
      alert('Microphone access denied. Please allow microphone permissions and try again.')
    }
  }

  const pauseRecording = () => {
    if (mediaRecorderRef.current?.state === 'recording') {
      mediaRecorderRef.current.pause()
      clearInterval(timerRef.current)
      setState('paused')
    }
  }

  const resumeRecording = () => {
    if (mediaRecorderRef.current?.state === 'paused') {
      mediaRecorderRef.current.resume()
      timerRef.current = setInterval(() => setElapsed(prev => prev + 1), 1000)
      setState('recording')
    }
  }

  const stopRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop()
    }
    clearInterval(timerRef.current)
    setState('idle')
    setElapsed(0)
  }

  if (state === 'idle') {
    return (
      <button
        className="icon-btn mic-btn"
        onClick={startRecording}
        disabled={disabled}
        title="Record audio"
      >
        <Mic size={18} />
      </button>
    )
  }

  return (
    <div className="audio-recorder">
      <div className={`rec-indicator ${state === 'recording' ? 'active' : ''}`} />
      <span className="rec-timer">{formatTime(elapsed)}</span>
      {state === 'recording' ? (
        <button className="icon-btn" onClick={pauseRecording} title="Pause">
          <Pause size={16} />
        </button>
      ) : (
        <button className="icon-btn" onClick={resumeRecording} title="Resume">
          <Play size={16} />
        </button>
      )}
      <button className="icon-btn rec-stop" onClick={stopRecording} title="Stop & analyze">
        <Square size={16} />
      </button>
    </div>
  )
}

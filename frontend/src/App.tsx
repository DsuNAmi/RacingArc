import { useEffect, useRef, useState } from 'react'

import { fetchTask, uploadTrack } from './api/client'
import { UploadPanel } from './components/UploadPanel'
import type { TaskResponse } from './types/task'

const TERMINAL_STATES = new Set(['completed', 'failed'])
const STAGES = ['pending', 'validating', 'preprocessing', 'rebuilding', 'analyzing', 'rendering', 'completed'] as const

const STATUS_COPY: Record<TaskResponse['status'], { label: string; detail: string }> = {
  pending: { label: '已排队', detail: '任务已创建，等待进入分析流水线。' },
  validating: { label: '输入校验', detail: '正在检查图片格式、尺寸和可识别性。' },
  preprocessing: { label: '边界提取', detail: '正在识别赛道内外边界、起点和行驶方向。' },
  rebuilding: { label: '标准化重建', detail: '正在把赛道几何重建到统一坐标系。' },
  analyzing: { label: '理论线分析', detail: '正在生成闭环、平滑且不越界的理论行车线。' },
  rendering: { label: '结果导出', detail: '正在输出标准化底图、静态结果图和 GIF 动画。' },
  completed: { label: '分析完成', detail: '结果已经生成，可以直接预览和下载。' },
  failed: { label: '分析失败', detail: '任务终止，请根据错误提示调整输入后重试。' }
}

const ARTIFACT_SLOTS = [
  { key: 'normalized_track_url', title: '标准化赛道底图', description: '统一坐标和统一风格的赛道底图。' },
  { key: 'output_image_url', title: '理论行车线静态图', description: '叠加赛道和理论最快行车线的分析结果。' },
  { key: 'output_animation_url', title: '动态演示 GIF', description: '沿理论行车线完成一圈运动的动画输出。' }
] as const

function buildStatusSteps(task: TaskResponse) {
  const activeIndex = STAGES.indexOf(task.status === 'failed' ? 'rendering' : task.status)
  return STAGES.slice(0, -1).map((status, index) => {
    let state: 'pending' | 'active' | 'completed' | 'failed' = 'pending'
    if (task.status === 'failed' && index === Math.max(activeIndex, 0)) {
      state = 'failed'
    } else if (index < activeIndex) {
      state = 'completed'
    } else if (index === activeIndex && task.status !== 'completed') {
      state = 'active'
    } else if (task.status === 'completed') {
      state = 'completed'
    }

    return {
      status,
      state,
      label: STATUS_COPY[status].label,
      detail: status === task.status ? task.stage : STATUS_COPY[status].detail
    }
  })
}

function buildProgressValue(task: TaskResponse) {
  if (task.status === 'failed') {
    return 100
  }
  const stageIndex = STAGES.indexOf(task.status)
  return Math.max(8, Math.round(((stageIndex + 1) / STAGES.length) * 100))
}

function App() {
  const [task, setTask] = useState<TaskResponse | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const pollRef = useRef<number | null>(null)

  useEffect(() => {
    return () => {
      if (pollRef.current !== null) {
        window.clearInterval(pollRef.current)
      }
    }
  }, [])

  async function handleFileSelected(file: File) {
    setError(null)
    setTask(null)
    setIsSubmitting(true)

    try {
      const created = await uploadTrack(file)
      const initialTask = await fetchTask(created.task_id)
      setTask(initialTask)
      startPolling(created.task_id)
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : '提交任务失败。')
    } finally {
      setIsSubmitting(false)
    }
  }

  function startPolling(taskId: string) {
    if (pollRef.current !== null) {
      window.clearInterval(pollRef.current)
    }

    pollRef.current = window.setInterval(async () => {
      try {
        const nextTask = await fetchTask(taskId)
        setTask(nextTask)
        if (TERMINAL_STATES.has(nextTask.status)) {
          if (pollRef.current !== null) {
            window.clearInterval(pollRef.current)
          }
        }
      } catch (caughtError) {
        setError(caughtError instanceof Error ? caughtError.message : '轮询任务失败。')
        if (pollRef.current !== null) {
          window.clearInterval(pollRef.current)
        }
      }
    }, 1500)
  }

  const progressValue = task ? buildProgressValue(task) : 0
  const progressSteps = task ? buildStatusSteps(task) : []
  const statusCopy = task ? STATUS_COPY[task.status] : null

  return (
    <main className="app-shell">
      <section className="hero panel">
        <p className="eyebrow">RacingArc</p>
        <h1>单张赛道图，输出理论最快行车线</h1>
        <p className="lead">
          这个 MVP 先打通上传、识别、标准化重绘、理论行车线生成、静态图导出和 GIF 动画演示。
        </p>
      </section>

      <UploadPanel disabled={isSubmitting} onFileSelected={handleFileSelected} />

      {error ? <section className="panel error-panel">{error}</section> : null}

      {task ? (
        <section className="grid-layout">
          <article className="panel task-panel">
            <p className="eyebrow">Task Status</p>
            <div className={`status-chip status-${task.status}`}>{statusCopy?.label}</div>
            <h2>{task.status}</h2>
            <p className="muted">{statusCopy?.detail}</p>
            <div className="progress-block" aria-label="analysis progress">
              <div className="progress-bar">
                <span style={{ width: `${progressValue}%` }} />
              </div>
              <strong>{progressValue}%</strong>
            </div>
            <ol className="status-list">
              {progressSteps.map((step) => (
                <li key={step.status} className={`status-step is-${step.state}`}>
                  <span className="status-dot" aria-hidden="true" />
                  <div>
                    <strong>{step.label}</strong>
                    <p>{step.detail}</p>
                  </div>
                </li>
              ))}
            </ol>
            {task.error_message ? <p className="error-copy">{task.error_message}</p> : null}
            <dl className="task-meta">
              <div>
                <dt>Task ID</dt>
                <dd>{task.task_id}</dd>
              </div>
              <div>
                <dt>Updated</dt>
                <dd>{new Date(task.updated_at).toLocaleString()}</dd>
              </div>
            </dl>
          </article>

          <article className="panel preview-panel">
            <p className="eyebrow">Artifacts</p>
            <h2>分析输出</h2>
            <p className="muted">结果会随着任务推进逐步可见，完成后可以直接下载或新标签页查看。</p>
            <div className="artifact-grid">
              {ARTIFACT_SLOTS.map((artifact) => {
                const url = task[artifact.key]
                return (
                  <figure key={artifact.key} className={`artifact-card${url ? '' : ' is-empty'}`}>
                    {url ? (
                      <img src={url} alt={artifact.title} />
                    ) : (
                      <div className="artifact-placeholder">等待当前阶段产出</div>
                    )}
                    <figcaption>
                      <strong>{artifact.title}</strong>
                      <span>{artifact.description}</span>
                    </figcaption>
                  </figure>
                )
              })}
            </div>
            <div className="download-row">
              {task.normalized_track_url ? (
                <a href={task.normalized_track_url} target="_blank" rel="noreferrer">
                  查看标准化底图
                </a>
              ) : null}
              {task.output_image_url ? (
                <a href={task.output_image_url} target="_blank" rel="noreferrer">
                  下载静态结果图
                </a>
              ) : null}
              {task.output_animation_url ? (
                <a href={task.output_animation_url} target="_blank" rel="noreferrer">
                  打开 GIF 动画
                </a>
              ) : null}
            </div>
          </article>
        </section>
      ) : null}
    </main>
  )
}

export default App

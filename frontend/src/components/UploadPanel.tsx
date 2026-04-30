import { useId, useState } from 'react'

interface UploadPanelProps {
  disabled: boolean
  onFileSelected: (file: File) => void
}

export function UploadPanel({ disabled, onFileSelected }: UploadPanelProps) {
  const inputId = useId()
  const [isDragging, setIsDragging] = useState(false)
  const [selectedName, setSelectedName] = useState<string | null>(null)

  function submitFile(file: File) {
    setSelectedName(file.name)
    onFileSelected(file)
  }

  return (
    <section className="panel upload-panel">
      <div>
        <p className="eyebrow">Track Input</p>
        <h2>上传一张俯视赛道图</h2>
        <p className="muted">
          支持 PNG、JPG、JPEG、WEBP。推荐提供带起点和方向标记、边界清晰的闭环赛道图。
        </p>
      </div>
      <label
        className={`upload-dropzone${disabled ? ' is-disabled' : ''}${isDragging ? ' is-dragging' : ''}`}
        htmlFor={inputId}
        onDragEnter={(event) => {
          event.preventDefault()
          if (!disabled) {
            setIsDragging(true)
          }
        }}
        onDragOver={(event) => {
          event.preventDefault()
          if (!disabled) {
            setIsDragging(true)
          }
        }}
        onDragLeave={(event) => {
          event.preventDefault()
          if (event.currentTarget === event.target) {
            setIsDragging(false)
          }
        }}
        onDrop={(event) => {
          event.preventDefault()
          setIsDragging(false)
          if (disabled) {
            return
          }
          const nextFile = event.dataTransfer.files?.[0]
          if (nextFile) {
            submitFile(nextFile)
          }
        }}
      >
        <input
          id={inputId}
          type="file"
          accept=".png,.jpg,.jpeg,.webp,image/png,image/jpeg,image/webp"
          disabled={disabled}
          onChange={(event) => {
            const nextFile = event.target.files?.[0]
            if (nextFile) {
              submitFile(nextFile)
            }
          }}
        />
        <div className="upload-copy">
          <span>{disabled ? '正在提交并启动分析任务' : '点击选择图片或拖入此区域'}</span>
          <strong>{selectedName ?? '建议使用清晰的闭环赛道图'}</strong>
        </div>
      </label>
    </section>
  )
}

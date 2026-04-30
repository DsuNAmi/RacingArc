import type { TaskCreatedResponse, TaskResponse } from '../types/task'

export async function uploadTrack(file: File): Promise<TaskCreatedResponse> {
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch('/api/tasks', {
    method: 'POST',
    body: formData
  })

  if (!response.ok) {
    throw new Error('上传失败，请稍后重试。')
  }

  return response.json()
}

export async function fetchTask(taskId: string): Promise<TaskResponse> {
  const response = await fetch(`/api/tasks/${taskId}`)
  if (!response.ok) {
    throw new Error('任务查询失败。')
  }
  return response.json()
}

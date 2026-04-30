export type TaskStatus =
  | 'pending'
  | 'validating'
  | 'preprocessing'
  | 'rebuilding'
  | 'analyzing'
  | 'rendering'
  | 'completed'
  | 'failed'

export interface TaskCreatedResponse {
  task_id: string
  status: TaskStatus
}

export interface TaskResponse {
  task_id: string
  status: TaskStatus
  stage: string
  error_message: string | null
  normalized_track_url: string | null
  racing_line_url: string | null
  output_image_url: string | null
  output_animation_url: string | null
  created_at: string
  updated_at: string
}

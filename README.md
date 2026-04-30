# RacingArc

RacingArc 是一个基于单张赛道俯视图的理论最快行车线分析工具。当前版本已经打通从图片上传、任务轮询、赛道识别、标准化重建、理论行车线生成，到静态结果图与 GIF 动画导出的最小可用闭环。

## 当前版本能做什么

- 上传 PNG、JPG、JPEG、WEBP 赛道图并创建分析任务。
- 对输入图片执行基础校验，包括格式、尺寸、可读性和对比度检查。
- 提取闭环赛道的内外边界，并基于启发式方法识别起点和行驶方向。
- 将识别结果转换为统一坐标系下的标准化赛道数据。
- 生成一条连续、平滑、闭环且尽量保持不越界的理论行车线。
- 导出 3 类结果产物：标准化赛道底图、理论行车线静态图、沿路线运动一圈的 GIF 动画。
- 在前端页面展示任务状态、进度、预览图和下载入口。

## 当前版本特性说明

### 后端能力

- FastAPI 提供上传、任务查询和结果获取接口。
- 任务状态采用文件存储，便于本地调试和 MVP 快速落地。
- 图像分析链路拆分为校验、检测、标准化、路线生成、渲染几个独立阶段。
- 错误会回写到任务记录中，前端可直接展示失败原因。

### 前端能力

- React + Vite 构建上传与结果展示界面。
- 支持点击上传和拖拽上传。
- 自动轮询任务状态，展示阶段进度条和处理步骤。
- 输出结果支持直接预览、打开和下载。

## 技术架构

### 架构概览

RacingArc 采用前后端分离结构：

- `frontend/` 负责文件上传、任务轮询、结果预览和下载。
- `backend/` 负责文件接收、任务调度、图像识别、几何重建和结果渲染。
- `data/` 负责本地持久化上传文件、任务 JSON 和导出产物。

### 后端处理链路

后端围绕单个任务按阶段推进：

1. `pending`：任务创建完成，等待执行。
2. `validating`：校验输入图片的格式、尺寸、可读性和基础质量。
3. `preprocessing`：提取候选赛道区域，识别内外边界、起点和方向。
4. `rebuilding`：生成标准化赛道几何模型，包括中心线和宽度信息。
5. `analyzing`：基于曲率和赛道宽度生成理论行车线。
6. `rendering`：导出标准化底图、静态结果图和 GIF 动画。
7. `completed` / `failed`：输出最终状态与结果地址或错误信息。

### 核心模块划分

```text
backend/app/api/            HTTP 路由
backend/app/services/       任务编排与任务存储
backend/app/algorithms/     图像校验、识别、标准化、行车线、渲染
backend/app/models/         几何与任务模型
backend/app/schemas/        API 响应模型
frontend/src/api/           前端接口访问
frontend/src/components/    页面组件
frontend/src/types/         前端任务类型定义
data/uploads/               上传图片
data/tasks/                 任务状态 JSON
data/outputs/               生成的 PNG 和 GIF 结果
```

### 技术选型

- 前端：React 19、TypeScript、Vite
- 后端：FastAPI、Pydantic、Uvicorn
- 图像与几何处理：OpenCV、NumPy、SciPy、Pillow、imageio
- 存储方式：本地文件系统

## 已实现接口

- `POST /api/tasks`：上传赛道图并创建分析任务
- `GET /api/tasks/{task_id}`：查询任务状态和结果链接
- `GET /api/tasks/{task_id}/result`：获取结果文件链接
- `GET /health`：服务健康检查

## 本地运行

### 启动后端

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

后端默认运行在 `http://127.0.0.1:8000`。

### 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端默认运行在 `http://127.0.0.1:5173`，并通过 Vite 代理转发 `/api`、`/artifacts`、`/health` 到后端。

## 目录结构

```text
RacingArc/
	backend/   FastAPI 服务与算法流水线
	frontend/  React 前端页面
	data/      上传文件、任务记录与输出产物
	docs/      架构说明与补充文档
```

## 当前限制

- 理论行车线仍是几何启发式结果，不是高精度车辆动力学最优解。
- 起点和方向识别依赖颜色和几何启发式，复杂图样下仍可能识别失败或退化为安全默认值。
- 任务存储当前是本地 JSON 文件，适合 MVP 和单机调试，不适合多实例生产部署。
- 对复杂真实赛道图的鲁棒性还需要继续迭代样本和规则。

## 下一步建议

- 用更多真实赛道图片增强识别与失败提示。
- 优化连续弯和长直道前关键弯的理论行车线策略。
- 增加人工修正起点、方向和边界的能力。
- 将本地任务存储升级为更适合生产的异步任务队列与持久化方案。

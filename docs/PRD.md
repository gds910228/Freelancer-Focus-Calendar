# 自由职业者专注日历（Freelancer's Focus Calendar）- PRD
版本：v0.1  
日期：2025-08-15

## 1. 引言
### 1.1 项目背景与目标
为自由职业者提供一个简洁高效的个人日程与待办管理服务，通过“自然轻量的事件创建、可靠的提醒机制、直观的日/周/月视图、与 Google Calendar 的双向同步”，减少时间管理的摩擦成本，提升工作专注度。

### 1.2 目标用户画像
- 人群：自由职业者（设计师、开发者、咨询师、创作者、摄影师等）
- 需求特征：同时处理多个客户/项目、频繁切换任务、需要跨设备/跨系统统一管理日程
- 关键痛点：分散的安排、错过提醒、难以统筹全局

### 1.3 核心价值主张
- 极简创建与维护：低摩擦的事件录入与编辑
- 不错过关键节点：可靠的预提醒和准点提醒（Webhook 回调）
- 清晰全局视图：日/周/月三视图覆盖
- 无缝融入现有工作流：Google Calendar 双向同步

## 2. 功能需求
### 2.1 功能列表（Must / Should / Could）
- Must
  - 事件管理（CRUD）
  - 提醒（Webhook 回调）
  - 日/周/月视图查询
  - Google Calendar 双向同步（最小可用版）
- Should
  - 标签与客户名称归类（检索/过滤）
  - 时区一致性处理（用户时区）
  - 基本搜索与筛选（按日期范围、标签、客户）
- Could（后续迭代）
  - 重复事件（RRULE）
  - 多提醒策略（多时间点）
  - 多渠道提醒（邮件/SMS/推送）
  - 其他日历提供商（Outlook/iCloud）

### 2.2 用户故事 / 用例
- 创建事件
  - 作为自由职业者，我希望快速创建事件（标题、开始/结束时间），以免遗忘约会/截止时间。
- 设置提醒
  - 我希望为事件设置提醒并在设定时间通过我的回调地址收到通知，以便提前准备。
- 浏览日历
  - 我希望按日/周/月视图查看我的安排，以便规划时间。
- Google 同步
  - 我希望与 Google Calendar 双向同步，使任何一端的变更都能反映在另一端，避免重复维护。

### 2.3 功能详细说明
#### 2.3.1 事件模型（Event）
- 字段
  - id（UUID）
  - title（必填，字符串，1~200）
  - start_time（必填，ISO 8601，含时区）
  - end_time（可选，ISO 8601，含时区；若缺省，默认按 30 分钟时长或仅时间点）
  - description（可选，0~2000）
  - client_name（可选，0~200）
  - tags（字符串数组，可选）
  - created_at / updated_at（系统字段）
  - source（local 或 google）
  - source_ext_id（第三方事件 id，用于双向同步）
- 校验
  - start_time <= end_time（若有）
  - 标题非空
- 行为
  - 创建、读取、更新、删除（软删可选，首版硬删）

#### 2.3.2 提醒（Webhook）
- 注册
  - 用户可注册一个或多个回调地址（url、secret、事件过滤策略）
- 触发
  - 后端根据事件的 reminder_time（由 start_time 推导或显式指定）触发回调
- 回调请求
  - Method: POST
  - Headers:
    - Content-Type: application/json
    - X-Signature: HMAC-SHA256(body, secret) 十六进制或 Base64
  - Body 示例：
    {
      "event_id": "uuid",
      "title": "Design Review",
      "start_time": "2025-08-16T10:00:00+08:00",
      "end_time": "2025-08-16T11:00:00+08:00",
      "description": "Review with client",
      "client_name": "ACME",
      "tags": ["design","review"],
      "trigger_time": "2025-08-16T09:45:00+08:00"
    }
- 重试策略
  - 失败重试：指数退避（如 1m / 5m / 15m / 1h，上限 N 次）
  - 成功判定：2xx
- 安全
  - HMAC 校验；IP 白名单（可选）；回调 URL 必须为 HTTPS（推荐）

#### 2.3.3 日/周/月视图
- 查询参数
  - date（参考日期，ISO 日期或日期时间）
  - view=day|week|month
  - filters：tags、client_name、keyword
- 计算范围
  - day：当天 00:00~23:59:59（用户时区）
  - week：周一 00:00 至 周日 23:59:59（或按区域习惯配置）
  - month：当月首日 00:00 至 月末 23:59:59
- 返回
  - 区间内事件列表，必要的汇总信息（数量、按天分组）

#### 2.3.4 Google Calendar 双向同步（MVP）
- 鉴权
  - OAuth2 授权，离线访问（refresh token）
  - 安全存储 token（加密）
- 我方 → Google
  - 本地创建/更新/删除事件，同步到 Google（维护 source 与 source_ext_id）
- Google → 我方
  - 拉取 Google 变更（增量同步：syncToken / nextSyncToken）
  - 可选：Push Notifications（watch channels），首版允许轮询
- 冲突策略（MVP）
  - “最新更新时间优先”，保留另一侧作为上次版本（可在活动日志中可见）
- 区域/时区
  - 统一使用用户时区存储与转换，避免漂移

### 2.4 API 概览（草案）
- 健康检查
  - GET /healthz
- 认证与账户（MVP 简化）
  - API Key（Header: X-API-Key）或单用户模式（比赛阶段）
  - Google OAuth2：GET /auth/google/start, GET /auth/google/callback
- 事件
  - POST /events
  - GET /events/:id
  - PATCH /events/:id
  - DELETE /events/:id
  - GET /events?start=...&end=...&tags=...&client_name=...&q=...
- 视图
  - GET /calendar?date=...&view=day|week|month&filters=...
- Webhook
  - POST /webhooks（注册）
  - DELETE /webhooks/:id
- 同步
  - POST /sync/google/push (可选)
  - POST /sync/google/pull
  - GET /sync/status

### 2.5 数据存储与结构（MVP）
- 数据库：SQLite（开发与演示）；可替换为 Postgres
- 表：events, webhooks, oauth_tokens, sync_state
- 索引：start_time、source_ext_id、tags（JSON/关联表）

## 3. 非功能性需求
- 性能：常规查询 P95 < 200ms；视图查询 P95 < 400ms（1k 级事件）
- 可用性：提醒触发可靠率 ≥ 99.9%（以回调投递为准）
- 安全性：敏感信息加密存储；回调签名校验；HTTPS
- 可靠性：失败重试与幂等；同步断点续传；日志追踪
- 可维护性：清晰模块边界；完备 OpenAPI；基础单元/集成测试覆盖

## 4. 范围与限制
- 本期范围（MVP）
  - 事件 CRUD、Webhook 提醒、日/周/月视图、Google 双向同步（轮询增量）
  - 基础认证、日志与错误处理、OpenAPI 文档
- 暂不包含
  - 高级权限/多租户、共享日历、多提醒渠道、复杂重复规则编辑器、移动端应用
- 假设与依赖
  - Google API 可用；服务器具备外网访问与 HTTPS 能力

## 5. 初步 UI/UX 构想（API 优先）
- 首期以 API/文档为主（OpenAPI + 示例）
- 若需要简单 Web 控制台：登陆、Webhook 管理、事件预览、OAuth 授权状态

## 6. 未来展望
- 重复事件与自然语言创建
- 多渠道提醒（Mail/SMS/Push）
- 多提供商集成（Outlook/iCloud）
- 团队共享、权限与审计
- 日程智能冲突检测与优化建议

## 7. 交付物（MVP）
- 运行服务（FastAPI）
- OpenAPI 文档与使用示例
- 基础测试与演示数据
- 部署与配置说明
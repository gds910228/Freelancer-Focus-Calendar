## To Do
- [ ] 阶段一：项目初始化
  - [x] 建立项目结构（app/：api、schemas、models、services、infra）
  - [x] 配置依赖（fastapi, uvicorn, pydantic, python-dotenv, sqlmodel, apscheduler, httpx, google-api-python-client）
  - [x] 数据库接入（SQLite + SQLModel）
  - [x] 健康检查接口 GET /healthz
  - [ ] 日志与全局错误处理
- [ ] 阶段二：事件管理（CRUD）
  - [x] 定义 Event 模型与迁移
  - [x] 实现 POST/GET/PATCH/DELETE /events
  - [x] 列表查询与筛选（时间范围、标签、客户、关键字）
  - [ ] 单元测试（模型与API）
- [ ] 阶段三：日/周/月视图
  - [ ] 视图范围计算（按用户时区）
  - [ ] GET /calendar?date=&view=day|week|month&filters=...
  - [ ] 性能优化（索引、分页）
- [ ] 阶段四：Webhook 提醒
  - [ ] Webhook 注册/管理（签名 HMAC）
  - [ ] 调度与触发（APScheduler）
  - [ ] 重试与幂等（指数退避）
  - [ ] 集成测试（模拟接收端）
- [ ] 阶段五：Google Calendar 双向同步
  - [ ] OAuth2 授权流程（离线 token）
  - [ ] 我方→Google 的事件同步
  - [ ] Google→我方 增量拉取（syncToken）
  - [ ] 冲突解决策略与审计日志
- [ ] 阶段六：安全与文档
  - [ ] API Key 鉴权（比赛阶段简化）
  - [ ] OpenAPI 文档与示例
  - [ ] 错误码与故障注入（可选）
  - [ ] 部署指南与环境变量说明
- [ ] 阶段七：演示与样例
  - [ ] 种子数据与演示脚本
  - [ ] Postman/HTTPie 示例

## Doing
- [ ] 阶段一：项目初始化

## Done
- [x] PRD v0.1 创建（docs/PRD.md）
- [x] 任务看板初始化（docs/tasks.md）
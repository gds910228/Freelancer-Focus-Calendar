# MCP集成——确保启动后所有服务可用

## Core Features

- 通过 MCP 工具调用后端服务（healthz、create_event、list_events、get_calendar、register_webhook）

- 统一/显式配置后端基地址，避免端口不一致造成连接失败

- 稳健的超时与错误提示（已在 FastMCP 封装中设定）

- 操作指引：PowerShell 环境用 Invoke-RestMethod，避免 curl 兼容问题

## Tech Stack

{
  "Web": {
    "arch": "html",
    "component": null
  },
  "iOS": null,
  "Android": null
}

## Design

MCP Server 使用 FastMCP(transport='sse')，后端 FastAPI 运行在本地。servers/calendar_mcp.py 中 API_BASE = env('CALENDAR_API_BASE', 默认 http://127.0.0.1:8001)。健康检查、create_event、list_events、get_calendar 已通过。

## Plan

Note: 

- [ ] is holding
- [/] is doing
- [X] is done

---

[X] 对齐端口或设置CALENDAR_API_BASE

[X] MCP工具 healthz 验证

[X] MCP工具 create_event 验证

[X] MCP工具 list_events 验证

[X] MCP工具 get_calendar 验证

[ ] MCP工具 register_webhook 验证

[ ] 补充 docs/PRD.md 与 docs/tasks.md

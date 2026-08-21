# Amazon Product Launch Agent 项目规则

本项目存放可共享的 Codex Agent、店小秘 Amazon Listing MCP 源码与团队说明，不存放 MCP 本地配置、账号、Cookie、API Key、Access Token、环境变量或业务运行数据。

## 工作边界

1. Agent 必须以用户确认的产品事实为准；市场与竞品数据只可用于调研、定位和选词。
2. 站点未指定时，默认 Amazon US。Sif 与卖家精灵用于关键词、趋势和流量信号的交叉验证；两项 MCP 已配置且可用时默认直接使用，无需逐项员工授权。
3. 所有数值结论说明数据来源、站点、时间范围与属性；估算与趋势信号不得表述为事实。
4. 未经明确“立项 SKU/产品名”确认，不得产出最终 Listing 或调用店小秘填表；未经明确“确认填充 SKU”（可附产品名）确认，不得调用填表工具。
5. 店小秘的类目、产品 ID、图片审核、最终保存与提交必须由员工手动完成。不得自动发布。
6. 不修改广告、价格、Listing、库存、采购单或其他外部业务数据。
7. `mcp/dianxiaomi_amazon/` 中的 MCP 只生成和校验 JSON，并按人工暂停节点填入草稿；不得在其中调用模型生成文案或绕过最终人工步骤。

## 共享与验证

1. 允许提交共享 Agent、`.codex/config.toml.example`、MCP 源码、依赖、模板、文档与非敏感工作流；`.codex/config.toml` 和所有凭据仍必须忽略。
2. 每次修改 Agent 后，使用 TOML 解析器校验语法；每次修改 MCP 后，运行 Python 编译检查，并确认 `.gitignore` 仍忽略本地配置和敏感数据。

# Amazon Product Launch Agent 项目规则

本项目只存放可共享的 Codex Agent 定义与使用说明，不存放 MCP 配置、账号、Cookie、API Key、Access Token、环境变量或业务运行数据。

## 工作边界

1. Agent 必须以用户确认的产品事实为准；市场与竞品数据只可用于调研、定位和选词。
2. 站点未指定时，默认 Amazon US。Sif 用于关键词、趋势和流量信号；卖家精灵仅在员工明确授权且 MCP 可用时使用。
3. 所有数值结论说明数据来源、站点、时间范围与属性；估算与趋势信号不得表述为事实。
4. 未经明确“立项 SKU/产品名”确认，不得产出最终 Listing 或调用店小秘填表；未经明确“确认填充 SKU/产品名”确认，不得调用填表工具。
5. 店小秘的类目、产品 ID、图片审核、最终保存与提交必须由员工手动完成。不得自动发布。
6. 不修改广告、价格、Listing、库存、采购单或其他外部业务数据。

## 共享与验证

1. 仅允许提交 `.codex/agents/amazon_product_launch.toml` 作为 Codex 配置。
2. 每次修改 Agent 后，使用 TOML 解析器校验语法，并确认 `.gitignore` 仍忽略本地配置和敏感数据。

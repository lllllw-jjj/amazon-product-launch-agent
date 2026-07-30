# Amazon Product Launch Agent

这是一个面向团队共享的 Codex 自定义 Agent，用于亚马逊新品从市场调研、立项、Listing 准备到店小秘草稿填充的受控流程。

## 内容

- `.codex/agents/amazon_product_launch.toml`：可共享的 Agent 定义。
- `AGENTS.md`：项目级安全和流程约束。
- `.gitignore`：仅允许该 Agent 文件进入 Git，继续忽略本地配置、凭据、浏览器会话与运行时文件。

## 员工使用

1. 在本机的 Codex 中配置并授权 Sif MCP、卖家精灵 MCP 与店小秘 Amazon Listing MCP。卖家精灵仅在业务人员明确允许时使用。
2. 使用自己的店小秘浏览器登录态；不得共享或提交 Cookie、账号信息或 Token。
3. 在 Codex 中打开本项目后，选择 `amazon_product_launch` Agent。
4. 调研阶段先要求 Agent 输出报告和数据缺口；只有明确发送“立项 SKU/产品名”后才生成 Listing。
5. 只有明确发送“确认填充 SKU/产品名”后才允许启动店小秘草稿填充。类目、产品 ID、图片审核与最终保存或提交均由员工手动完成。

## 说明

Agent 未指定模型，因此各员工沿用自己的 Codex 默认模型配置。若 MCP 不可用，Agent 会说明数据缺失及影响，不会编造数据。

# Amazon Product Launch Agent

团队共享的 Codex 新品上市项目：在一个仓库中提供市场调研 Agent 和店小秘 Amazon Listing MCP。流程覆盖调研、立项、Listing 准备与店小秘草稿填充；最终保存、提交和发布始终由员工手动完成。

## 目录

- `.codex/agents/amazon_product_launch.toml`：共享新品上市 Agent。
- `.codex/config.toml.example`：店小秘 MCP 的非敏感项目配置示例。
- `mcp/dianxiaomi_amazon/`：店小秘 MCP 源码、依赖、网页模板和诊断脚本。
- `docs/`：MCP API、安全规则、配置说明和团队使用指南。

## 安装店小秘 MCP

在仓库根目录执行：

```bash
python -m venv mcp/dianxiaomi_amazon/.venv
source mcp/dianxiaomi_amazon/.venv/bin/activate
pip install -r mcp/dianxiaomi_amazon/requirements.txt
playwright install chromium
```

将 `.codex/config.toml.example` 复制为本机的 `.codex/config.toml`。该本地文件被 Git 忽略；如使用虚拟环境，请让 `command = "python"` 指向已安装上述依赖的 Python 运行环境。不要把账号、Cookie、Token 或绝对个人路径写入共享文件。

配置示例会启动本仓库内的 `mcp/dianxiaomi_amazon/mcp_server.py`。也可在激活虚拟环境后运行：

```bash
python mcp/dianxiaomi_amazon/mcp_server.py
```

## 使用流程

1. 各员工在本机配置并授权 Sif MCP、卖家精灵 MCP 与本仓库的店小秘 MCP。Sif 与卖家精灵在已配置且服务可用时默认用于交叉验证，无需逐项员工允许。
2. 在 Codex 打开本仓库并选择 `amazon_product_launch` Agent。Agent 没有指定模型，因此沿用使用者自己的 Codex 默认模型配置。
3. 调研阶段仅输出市场需求、趋势、关键词、竞品、价格带、痛点、机会、风险、来源与数据缺口。未明确发送“立项 SKU/产品名”前，不生成最终 Listing，也不调用填表工具。
4. 立项后，提供真实产品、供应商和合规资料。Agent 必须先读取 `get_listing_template`，再生成 Listing JSON，并调用 `validate_listing_json` 校验。
5. 员工明确发送“确认填充 SKU”后，Agent 才可调用 `fill_dianxiaomi_listing`。浏览器打开后，员工使用自己的店小秘登录态操作。
6. 产品分类、产品 ID、图片审核、最终保存、提交和发布必须由员工手动完成。填表后 Agent 仅汇报已填字段、错误和人工待办。

## 验证

```bash
python -m compileall mcp/dianxiaomi_amazon
```

更多说明见 [团队使用指南](docs/团队使用指南.md)、[MCP API](docs/API.md) 和 [安全与人工确认规则](docs/文档/安全与人工确认规则.md)。

# 店小秘 Amazon Listing MCP 项目

这个版本保留原项目的 Flask 网页入口和 Playwright 自动填表逻辑，但把 Listing 生成逻辑从项目中移除：

- **Codex 负责生成 Listing JSON**
- **MCP Server 负责校验 JSON、启动 Playwright、控制填表流程**
- **项目内部不再调用 MiniMax/OpenAI 生成 Listing**
- **最终提交、产品分类、产品 ID、图片上传必须人工完成**

## 1. 安装

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

## 2. 作为 MCP Server 给 Codex 调用

在 Codex 中添加 MCP：

```bash
codex mcp add dianxiaomi_amazon_listing -- python /你的项目路径/mcp_server.py
codex mcp list
```

也可以参考 `.codex/config.toml.example` 手动配置。

## 3. MCP 工具

### `get_listing_template`

返回 Codex 应生成的 JSON 字段说明、示例和注意事项。

### `validate_listing_json`

校验并标准化 Codex 已生成的 Listing JSON。不会调用大模型，也不会打开浏览器。

### `fill_dianxiaomi_listing`

启动 Playwright，把 Listing JSON 填入店小秘 Amazon 刊登页面。不会自动提交。

### `get_fill_status`

查询当前填表状态，例如是否暂停在分类选择或产品 ID 步骤。

### `continue_fill_step`

人工完成当前步骤后继续执行：

```json
{"step": "category"}
```

或：

```json
{"step": "product_id"}
```

### `stop_fill_process`

停止当前 Playwright 填表进程并清理状态文件。

## 4. 推荐工作流

1. 用户把商品资料给 Codex。
2. Codex 调用 `get_listing_template` 查看字段结构。
3. Codex 直接生成 Listing JSON。
4. Codex 调用 `validate_listing_json` 校验。
5. Codex 调用 `fill_dianxiaomi_listing` 启动店小秘填表。
6. 浏览器打开后，用户登录店小秘。
7. 暂停在产品分类时，用户手动选择分类，然后 Codex 调用：

```json
{"step": "category"}
```

8. 暂停在产品 ID 时，用户手动填写或自动获取产品 ID，然后 Codex 调用：

```json
{"step": "product_id"}
```

9. 填写完成后，用户检查字段、上传图片、手动提交。

## 5. Web UI 仍然保留

启动网页：

```bash
python app.py
```

打开：

```text
http://127.0.0.1:5000
```

网页现在用于：

- 查看 Codex 生成 JSON 的提示词
- 粘贴 Codex 生成的 Listing JSON
- 校验 JSON
- 启动店小秘填表
- 查看暂停状态并继续

## 6. Listing JSON 示例

```json
{
  "title": "Bluetooth 5.3 Wireless Earbuds with Noise Cancelling, 40H Playtime, IPX7 Waterproof, Black",
  "product_identifier": "SoundWave Wireless Earbuds Black",
  "product_id_type": "EAN",
  "brand": "SoundWave",
  "manufacturer": "SoundWave",
  "sales_form": "single",
  "color": "Black",
  "description": "Experience clear wireless audio with Bluetooth 5.3 earbuds designed for workouts, commuting, and daily calls.",
  "bullet_points": [
    "Bluetooth 5.3 Connection: Stable wireless pairing with low latency for music, calls, and video.",
    "Long Battery Life: Up to 40 hours total playtime with the charging case.",
    "Noise Cancelling Calls: Built-in microphones help reduce background noise during calls.",
    "IPX7 Waterproof Design: Resists sweat and rain for gym, running, and outdoor use.",
    "Comfortable Fit: Lightweight earbuds with multiple ear tip sizes for daily wear."
  ],
  "standard_price": 39.99,
  "quantity": 100,
  "condition_type": "new_new",
  "product_type": "HEADPHONES",
  "item_keywords": "wireless-earbuds-bluetooth",
  "search_terms": "wireless earbuds bluetooth noise cancelling sport earphones waterproof",
  "shipping_channel": "FBM",
  "package_length": 10,
  "package_width": 10,
  "package_height": 6,
  "package_weight": 0.12,
  "image_urls": []
}
```

## 7. 安全边界

这个 MCP Server 不负责：

- 自动选择最终类目
- 自动获取或购买 EAN/UPC
- 自动上传图片
- 自动提交上架
- 自动编造 Listing 信息

这些步骤必须由人检查。

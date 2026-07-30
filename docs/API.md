# 店小秘 Amazon 刊登自动填写 — 接口文档

## 架构

```text
Codex 生成 Listing JSON → /api/validate 校验 → /api/fill 启动 Playwright → 店小秘页面
```

这个版本不再通过项目内部大模型生成 Listing。`/api/generate` 仅保留为兼容旧调用名，实际只接受 Codex 已经生成好的 JSON 并做校验。

## 填写流程

```text
1. 脚本自动：店铺账号 → 站点默认 → 产品标题 → 售卖形式 → UPC豁免
2. 暂停：用户手动选择「产品分类」
3. 脚本自动：Parent SKU → 品牌
4. 暂停：用户手动填写或自动获取「产品ID」
5. 脚本自动：价格 → 数量 → 产品属性动态匹配 → 物品状况 → 描述 → Bullet Points → Search Terms → 配送渠道
6. 用户手动检查字段、上传图片、最终提交
```

产品分类、产品 ID、图片上传、最终提交必须人工确认。

---

## 一、HTTP API

### 启动服务

```bash
python app.py
```

默认地址：

```text
http://127.0.0.1:5000
```

### GET /api/template

返回 Codex 应生成的 Listing JSON 字段说明和示例。

**响应：**

```json
{
  "ok": true,
  "supported_fields": {
    "title": "Amazon product title. English. Max 200 characters.",
    "brand": "Brand name."
  },
  "required_or_strongly_recommended": ["title", "brand", "description"],
  "example": {}
}
```

### POST /api/validate

校验并标准化 Codex 生成的 Listing JSON。

**请求：**

```json
{
  "attributes": {
    "title": "Bluetooth 5.3 Wireless Earbuds...",
    "brand": "SoundWave",
    "manufacturer": "SoundWave",
    "description": "...",
    "bullet_points": ["...", "...", "...", "...", "..."],
    "standard_price": 39.99,
    "quantity": 100,
    "search_terms": "wireless earbuds bluetooth"
  }
}
```

也可以传：

```json
{
  "json": "{\"title\": \"...\"}"
}
```

**成功响应：**

```json
{
  "ok": true,
  "errors": [],
  "warnings": [],
  "attributes": {
    "title": "Bluetooth 5.3 Wireless Earbuds...",
    "product_id_type": "EAN",
    "sales_form": "single",
    "quantity": 100,
    "condition_type": "new_new",
    "shipping_channel": "FBM"
  }
}
```

### POST /api/generate

兼容旧路由名。现在不再生成 Listing，只接受 Codex 已经生成好的 JSON，并返回标准化后的 `attributes`。

自然语言商品描述会被拒绝。

### POST /api/fill

启动 Playwright 填入店小秘表单。

**请求：**

```json
{
  "attributes": {
    "title": "Bluetooth 5.3 Wireless Earbuds...",
    "brand": "SoundWave",
    "manufacturer": "SoundWave",
    "description": "...",
    "bullet_points": ["...", "...", "...", "...", "..."],
    "standard_price": 39.99,
    "quantity": 100,
    "search_terms": "wireless earbuds bluetooth"
  }
}
```

**成功响应：**

```json
{
  "ok": true,
  "message": "Playwright 已启动",
  "pid": 12345,
  "warnings": [],
  "attributes": {}
}
```

### GET /api/fill/status

查询当前填表状态。

**可能响应：**

```json
{
  "ok": true,
  "paused": true,
  "step": "category",
  "message": "请手动选择「产品分类」"
}
```

或：

```json
{
  "ok": true,
  "done": true,
  "message": "填写完成"
}
```

### POST /api/fill/continue

人工完成暂停步骤后继续。

**请求：**

```json
{"step": "category"}
```

或：

```json
{"step": "product_id"}
```

### POST /api/fill/stop

停止当前 Playwright 填表进程并清理状态文件。

---

## 二、MCP 工具

MCP Server：

```bash
python mcp_server.py
```

工具：

- `get_listing_template`
- `validate_listing_json`
- `fill_dianxiaomi_listing`
- `get_fill_status`
- `continue_fill_step`
- `stop_fill_process`

---

## 三、CLI 用法

仍然保留原来的 `filler.py` 直接调用方式：

```bash
python filler.py '{"title":"Test Product","brand":"Test","description":"...","bullet_points":["a","b","c","d","e"],"standard_price":19.99}'
```

跳过暂停：

```bash
python filler.py '{"title":"Test Product"}' --no-pause
```

Web 模式状态文件：

```bash
python filler.py '{"title":"Test Product"}' --web-mode
```

---

## 四、Listing JSON 字段

核心字段：

- `title`
- `product_identifier`
- `product_id_type`
- `brand`
- `manufacturer`
- `sales_form`
- `color`
- `description`
- `bullet_points`
- `standard_price`
- `quantity`
- `condition_type`
- `product_type`
- `item_keywords`
- `search_terms`
- `shipping_channel`
- `package_length`
- `package_width`
- `package_height`
- `package_weight`
- `image_urls`

`filler.py` 会尝试把额外 JSON 字段匹配到店小秘动态出现的产品属性字段。

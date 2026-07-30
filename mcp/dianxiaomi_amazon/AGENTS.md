# Codex 使用规则：店小秘 Amazon Listing MCP

这个项目的定位：**Codex 生成 Listing JSON，MCP/Playwright 负责填入店小秘**。

## 必须遵守

1. 不要在项目内部调用 MiniMax、OpenAI 或其他模型来生成 Listing。
2. Codex 自己根据用户提供的商品资料生成 JSON。
3. 不要编造事实：价格、尺寸、重量、材质、认证、品牌、型号、颜色等没有提供就留空或设为 `null`。
4. 最终上架提交必须由用户人工完成，MCP 工具不得点击最终提交。
5. 产品分类、产品 ID、图片上传、最终审核提交都必须人工确认。
6. 如果 JSON 缺少关键信息，先调用 `validate_listing_json` 看错误和提醒，再让用户补资料或人工补字段。

## 推荐调用顺序

1. 调用 `get_listing_template` 查看字段结构。
2. Codex 根据用户商品资料生成 Listing JSON。
3. 调用 `validate_listing_json` 校验并标准化。
4. 调用 `fill_dianxiaomi_listing` 启动浏览器填表。
5. 调用 `get_fill_status` 查看是否暂停。
6. 用户在浏览器中完成分类后，调用 `continue_fill_step(step="category")`。
7. 用户在浏览器中完成产品 ID 后，调用 `continue_fill_step(step="product_id")`。
8. 等待填写完成，提醒用户检查字段、上传图片、手动提交。

## 支持的核心字段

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

`filler.py` 也会尝试把 JSON 中额外字段匹配到店小秘动态出现的产品属性字段，所以可以保留类目相关属性字段。

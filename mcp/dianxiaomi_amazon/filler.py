"""
店小秘 Amazon 刊登表单自动填写
基于实际 DOM 结构：ant-design 框架
用法: python filler.py '<json_attributes>' [--no-pause] [--web-mode]
  --no-pause  跳过用户交互暂停
  --web-mode  使用文件信号代替 input()，配合 Web UI
"""
import json
import os
import sys
import time
import traceback

from playwright.sync_api import sync_playwright

DXD_URL = "https://www.dianxiaomi.com/web/amazon/add"
USER_DATA_DIR = os.path.join(os.path.dirname(__file__), ".browser-data")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, ".filler_state.json")
SIGNAL_FILE = os.path.join(BASE_DIR, ".filler_signal.txt")

# 已知的标准表单字段 label（用于排除，检测产品属性）
KNOWN_LABELS = {
    "店铺账号", "站点选择", "产品标题", "产品分类",
    "售卖形式", "UPC豁免", "小语种翻译", "来源URL",
    "Parent SKU", "产品ID", "品牌", "制造商",
    "价格", "产品数量", "销售开始时间", "销售结束时间",
    "产品描述", "物品状况", "状况描述", "产品图片",
    "处理时间", "配送渠道", "运费模板", "Search Terms",
}


def web_pause(step, message, timeout=600):
    """Web 模式：写状态文件，轮询信号文件等待继续"""
    state = {"paused": True, "step": step, "message": message}
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f)
    print(f"\n  [WAIT] {message}")

    # 清除旧的信号文件
    if os.path.exists(SIGNAL_FILE):
        os.remove(SIGNAL_FILE)

    # 轮询信号文件
    elapsed = 0
    while elapsed < timeout:
        time.sleep(1)
        elapsed += 1
        if os.path.exists(SIGNAL_FILE):
            sig = open(SIGNAL_FILE, "r", encoding="utf-8").read().strip()
            if sig == step:
                os.remove(SIGNAL_FILE)
                print(f"  [OK] 收到 '{step}' 继续信号")
                break
        if os.path.exists(STATE_FILE):
            current = json.load(open(STATE_FILE, "r", encoding="utf-8"))
            if not current.get("paused"):
                break
    else:
        print(f"  [WARN] '{step}' 等待超时 ({timeout}s)，继续执行")

    # 清除暂停状态
    if os.path.exists(STATE_FILE):
        os.remove(STATE_FILE)


def web_done(message="填写完成"):
    """Web 模式：写完成状态"""
    state = {"paused": False, "done": True, "message": message}
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f)


def web_error(message: str):
    """Record a visible failure state so an automation error is never silent."""
    state = {"paused": False, "done": False, "error": message}
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)
    print(f"  [ERROR] {message}")


def cli_pause(step, message):
    """CLI 模式：用 input() 等待"""
    print()
    print("=" * 50)
    print(f">>> {message}")
    print(f"    完成后按 Enter 继续...")
    print("=" * 50)
    input()


def get_form_items(page):
    """返回当前所有可见 form-item 的 label→元素映射"""
    return page.evaluate("""
        () => {
            const items = [];
            document.querySelectorAll('.ant-form-item').forEach(el => {
                const rect = el.getBoundingClientRect();
                if (rect.height < 5) return;
                const labelEl = el.querySelector('.ant-form-item-label label');
                const label = labelEl ? labelEl.innerText.trim().replace(/\\n/g, ' ').replace(/\\s+/g, ' ').substring(0, 80) : '';
                if (!label) return;
                const disabled = el.querySelector('[disabled], .ant-select-disabled, .ant-input-disabled, input[disabled]');
                items.push({
                    label: label,
                    disabled: !!disabled,
                });
            });
            return items;
        }
    """)


def fill_form(attrs, no_pause=False, web_mode=False):
    with sync_playwright() as p:
        os.makedirs(USER_DATA_DIR, exist_ok=True)

        context = p.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIR,
            headless=False,
            channel=None,
            args=["--start-maximized"],
            no_viewport=True,
        )
        page = context.new_page()
        # Dianxiaomi keeps long-lived network connections open. Waiting for
        # ``networkidle`` therefore times out even after the form or login page
        # is ready, which tears down the persistent browser context on exit.
        page.goto(DXD_URL, wait_until="domcontentloaded", timeout=30000)

        if "login" in page.url.lower() or "passport" in page.url.lower():
            print("=" * 50)
            print("请手动登录店小秘账号...")
            print("=" * 50)
            page.wait_for_url("**/web/amazon/**", timeout=300000)
            page.goto(DXD_URL, wait_until="domcontentloaded", timeout=30000)

        time.sleep(5)
        try:
            page.wait_for_selector('input:visible, textarea:visible', timeout=15000)
        except Exception:
            pass
        time.sleep(2)

        print("=" * 50)
        print("开始填写店小秘表单")
        print("=" * 50)

        # ======================================================
        # 1. 基本信息（从上往下）
        # ======================================================
        print("\n[1. 基本信息]")

        # 1a. 店铺账号 → 第一个
        store = page.locator('.ant-form-item').filter(has_text="店铺账号").locator('.ant-select-selector').first
        if store.count() == 0:
            store = page.locator('.ant-select-selector').first
        if store.count() > 0:
            try:
                store.click()
                time.sleep(0.8)
                page.locator('.ant-select-dropdown:visible .ant-select-item').first.click()
                print("  [OK] 店铺账号 -> 第一个")
            except Exception as e:
                print(f"  [SKIP] 店铺账号: {e}")

        # 1b. 站点 → 默认美国，不动
        print("  [SKIP] 站点 -> 默认")

        # 1c. 产品标题
        title = attrs.get("title", "")
        if title:
            title_input = page.locator('input[placeholder="请输入"]').first
            if title_input.count() == 0:
                title_input = page.locator('.ant-form-item').filter(has_text="产品标题").locator('input:visible').first
            if title_input.count() > 0:
                try:
                    title_input.click()
                    title_input.fill("")
                    title_input.fill(title[:200])
                    print(f"  [OK] 产品标题 = {title[:50]}...")
                except Exception as e:
                    print(f"  [SKIP] 产品标题: {e}")
            else:
                print("  [SKIP] 未找到产品标题输入框")
        else:
            print("  [SKIP] 产品标题 (未提供)")

        # 1d. 售卖形式
        sales_form = attrs.get("sales_form", "single")
        if sales_form in ("single", "单品"):
            target = page.locator('label:has-text("单品")').first
        else:
            target = page.locator('label:has-text("多变种")').first
        if target.count() > 0:
            try:
                target.click()
                print(f"  [OK] 售卖形式 = {sales_form}")
            except Exception:
                pass
        else:
            fallback = page.locator('input[name="saleType"]').first
            if fallback.count() > 0:
                try:
                    fallback.click(timeout=3000)
                    print("  [OK] 售卖形式 (default)")
                except Exception:
                    print("  [SKIP] 售卖形式控件不可点击，保留页面默认值")
            else:
                print("  [SKIP] 未找到售卖形式控件，保留页面默认值")

        # 1e. UPC豁免 → 否
        upc_no = page.locator('label:has-text("否")').first
        if upc_no.count() > 0:
            try:
                upc_no.click()
                print("  [OK] UPC豁免 = 否")
            except Exception:
                pass

        # ======================================================
        # 2. 暂停 — 用户手动选择产品分类
        # ======================================================
        if not no_pause:
            if web_mode:
                web_pause("category", "请手动选择「产品分类」")
            else:
                cli_pause("category", "请手动选择「产品分类」：\n"
                    "    1. 点击「选择分类」按钮\n"
                    "    2. 在弹窗中选择类目并点击「选择」确认")

        time.sleep(2)

        # ======================================================
        # 3. 产品信息（分类选择后解锁的字段）
        # ======================================================
        print("\n[3. 产品信息]")

        # 3a. Parent SKU（分类选完应该解锁了）
        identifier = attrs.get("product_identifier", "") or title[:50] if title else ""
        pid_input = page.locator('input[placeholder*="Parent SKU"]')
        if pid_input.count() > 0:
            if pid_input.is_disabled():
                print("  [INFO] Parent SKU 仍为 disabled，跳过")
            else:
                pid_input.click()
                pid_input.fill("")
                pid_input.fill(identifier)
                print(f"  [OK] Parent SKU = {identifier[:40]}")
        else:
            print("  [MISS] Parent SKU")

        # 3b. 品牌
        brand = attrs.get("brand", "")
        if brand:
            brand_label = page.locator('label:has-text("品牌")').first
            if brand_label.count() > 0:
                row = brand_label.locator('xpath=ancestor::div[contains(@class,"ant-row")]').first
                if row.count() > 0:
                    brand_input = row.locator('input:not([type="hidden"])').first
                    if brand_input.count() > 0:
                        brand_input.click()
                        brand_input.fill("")
                        brand_input.fill(brand)
                        print(f"  [OK] 品牌 = {brand}")

        # ======================================================
        # 4. 暂停 — 用户手动填写产品ID
        # ======================================================
        if not no_pause:
            if web_mode:
                web_pause("product_id", "请手动填写「产品ID」")
            else:
                cli_pause("product_id", "请手动填写「产品ID」：\n"
                    "    1. 选择产品ID类型 (UPC/EAN/ASIN...)\n"
                    "    2. 输入产品ID 或点击「自动获取」")

        time.sleep(2)

        # ======================================================
        # 5. 点击"更多属性"（如果有）
        # ======================================================
        more_btns = page.locator('.ant-collapse-header:visible, [class*="collapse"]:visible:has-text("更多属性")').first
        if more_btns.count() > 0:
            try:
                more_btns.click()
                print("\n  [OK] 展开「更多属性」")
                time.sleep(1.5)
            except Exception:
                pass

        # ======================================================
        # 6. 价格 和 数量
        # ======================================================
        print("\n[6. 价格与数量]")

        # 6a. 价格
        price = attrs.get("standard_price")
        if price is not None:
            price_input = page.locator('input[name="price"]')
            if price_input.count() > 0:
                price_input.click()
                price_input.fill("")
                price_input.fill(str(price))
                print(f"  [OK] 价格 = ${price}")
            else:
                print(f"  [MISS] 价格 - 请手动填入 ${price}")

        # 6b. 数量
        qty = attrs.get("quantity", 100)
        qty_input = page.locator('input[placeholder*="产品数量"]')
        if qty_input.count() > 0:
            qty_input.click()
            qty_input.fill("")
            qty_input.fill(str(int(qty)))
            print(f"  [OK] 数量 = {qty}")

        # ======================================================
        # 7. 产品属性（分类选择后动态出现的字段）
        # ======================================================
        print("\n[7. 产品属性]")
        attr_count = 0
        form_items = get_form_items(page)
        print(f"  检测到 {len(form_items)} 个可见字段")

        for item in form_items:
            label = item["label"]
            # 跳过已知标准字段
            if label in KNOWN_LABELS:
                continue
            # 跳过 bullet point 变体
            if label.startswith("* Bullet Point"):
                continue
            if item["disabled"]:
                continue

            # 尝试从 attrs 中匹配
            matched_key = None
            matched_val = None

            # 精确匹配 label → attrs key
            for key, val in attrs.items():
                if not val:
                    continue
                # 多种匹配方式
                key_lower = key.lower().replace("_", " ").replace("-", " ")
                label_lower = label.lower().replace("：", "").replace(":", "").strip()
                if label_lower == key_lower or label_lower in key_lower or key_lower in label_lower:
                    matched_key = key
                    matched_val = val
                    break

            if matched_val is None:
                continue

            # 查找对应的表单元素并填写
            label_el = page.locator(f'label:has-text("{label}")').first
            if label_el.count() == 0:
                continue
            row = label_el.locator('xpath=ancestor::div[contains(@class,"ant-row")]').first
            if row.count() == 0:
                continue

            # 先尝试 ant-select
            sel = row.locator('.ant-select-selector').first
            if sel.count() == 0:
                sel = row.locator('.ant-select').first

            if sel.count() > 0:
                # ant-select 下拉
                try:
                    sel.click()
                    time.sleep(0.6)
                    # 尝试匹配选项
                    val_str = str(matched_val)
                    option = page.locator(
                        f'.ant-select-dropdown:visible .ant-select-item-option:has-text("{val_str}"),'
                        f'.ant-select-dropdown:visible .ant-select-item:has-text("{val_str}")'
                    ).first
                    if option.count() > 0:
                        option.click()
                        print(f"  [OK] {label} = {val_str}")
                        attr_count += 1
                    else:
                        # 选第一个
                        first_opt = page.locator(
                            '.ant-select-dropdown:visible .ant-select-item-option:not([aria-disabled="true"]),'
                            '.ant-select-dropdown:visible .ant-select-item:not([aria-disabled="true"])'
                        ).first
                        if first_opt.count() > 0:
                            first_opt.click()
                            print(f"  [OK] {label} = {val_str} (fallback first item)")
                            attr_count += 1
                        else:
                            page.keyboard.press("Escape")
                except Exception as e:
                    print(f"  [INFO] {label} select 失败: {e}")
            else:
                # 尝试 input
                inp = row.locator('input:not([type="hidden"]):not([readonly]):visible').first
                if inp.count() > 0:
                    try:
                        inp.click()
                        inp.fill("")
                        val_str = str(matched_val)
                        inp.fill(val_str[:200])
                        print(f"  [OK] {label} = {val_str}")
                        attr_count += 1
                    except Exception as e:
                        print(f"  [INFO] {label} input 失败: {e}")

        if attr_count == 0:
            print("  [INFO] 未检测到可自动填写的产品属性")

        # 兼容：制造商和颜色（如果上面没匹配到）
        manufacturer = attrs.get("manufacturer", "") or attrs.get("brand", "")
        if manufacturer:
            mfr_label = page.locator('label:has-text("制造商")').first
            if mfr_label.count() > 0:
                row = mfr_label.locator('xpath=ancestor::div[contains(@class,"ant-row")]').first
                if row.count() > 0:
                    mfr_input = row.locator('input:not([type="hidden"])').first
                    if mfr_input.count() > 0 and mfr_input.is_visible():
                        try:
                            mfr_input.click()
                            mfr_input.fill("")
                            mfr_input.fill(manufacturer)
                            print(f"  [OK] 制造商 = {manufacturer}")
                        except Exception:
                            pass

        color = attrs.get("color", "")
        if color:
            color_label = page.locator('label:has-text("颜色")').first
            if color_label.count() > 0:
                row = color_label.locator('xpath=ancestor::div[contains(@class,"ant-row")]').first
                if row.count() > 0:
                    color_input = row.locator('input:not([type="hidden"]):visible').first
                    if color_input.count() > 0:
                        try:
                            color_input.click()
                            color_input.fill("")
                            color_input.fill(color)
                            print(f"  [OK] 颜色 = {color}")
                        except Exception:
                            pass
                    else:
                        # select
                        color_sel = row.locator('.ant-select-selector').first
                        if color_sel.count() > 0:
                            try:
                                color_sel.click()
                                time.sleep(0.5)
                                opt = page.locator(
                                    f'.ant-select-dropdown:visible .ant-select-item:has-text("{color}")'
                                ).first
                                if opt.count() > 0:
                                    opt.click()
                                    print(f"  [OK] 颜色 = {color}")
                                else:
                                    page.keyboard.press("Escape")
                            except Exception:
                                pass

        # ======================================================
        # 8. 物品状况
        # ======================================================
        print("\n[8. 物品状况]")
        cond_label = page.locator('label:has-text("物品状况")').first
        if cond_label.count() > 0:
            row = cond_label.locator('xpath=ancestor::div[contains(@class,"ant-row")]').first
            if row.count() > 0:
                cond_sel = row.locator('.ant-select-selector').first
                if cond_sel.count() == 0:
                    cond_sel = row.locator('.ant-select').first
                if cond_sel.count() > 0:
                    try:
                        cond_sel.click()
                        time.sleep(0.8)
                        # 定位 "New(新的)"，排除 "Like New(像新的)" 等干扰项
                        dropdown_item = page.locator(
                            '.ant-select-dropdown:visible .ant-select-item-option:has-text("New(新的)"),'
                            '.ant-select-dropdown:visible .ant-select-item:has-text("New(新的)")'
                        ).first
                        if dropdown_item.count() == 0:
                            # fallback: 匹配含 "New" 但不含 "Like" 的项
                            dropdown_item = page.locator(
                                '.ant-select-dropdown:visible .ant-select-item-option:has-text("New"):not(:has-text("Like")),'
                                '.ant-select-dropdown:visible .ant-select-item:has-text("New"):not(:has-text("Like"))'
                            ).first
                        if dropdown_item.count() > 0:
                            dropdown_item.click()
                            print("  [OK] 物品状况 = NEW")
                        else:
                            first_item = page.locator(
                                '.ant-select-dropdown:visible .ant-select-item-option:not([aria-disabled="true"]),'
                                '.ant-select-dropdown:visible .ant-select-item:not([aria-disabled="true"])'
                            ).first
                            if first_item.count() > 0:
                                first_item.click()
                                print("  [OK] 物品状况 = 第一个")
                    except Exception as e:
                        print(f"  [INFO] 物品状况: {e}")

        # ======================================================
        # 9. 产品图片 → 跳过
        # ======================================================
        print("\n[9. 产品图片] 跳过 (需手动上传)")

        # ======================================================
        # 10. 描述信息
        # ======================================================
        print("\n[10. 描述信息]")

        desc = attrs.get("description", "") or attrs.get("product_description", "")
        if desc:
            desc_filled = False
            try:
                cke_result = page.evaluate("""
                    () => {
                        for (const id in CKEDITOR.instances) {
                            const editor = CKEDITOR.instances[id];
                            if (editor && editor.container && editor.container.isVisible()) {
                                return id;
                            }
                        }
                        return null;
                    }
                """)
                if cke_result:
                    page.evaluate(f"""
                        () => {{
                            const editor = CKEDITOR.instances['{cke_result}'];
                            if (editor) {{
                                editor.setData({json.dumps(desc[:1990])});
                            }}
                        }}
                    """)
                    desc_filled = True
                    print(f"  [OK] 产品描述 via CKEditor ({min(len(desc), 1990)} chars)")
            except Exception as e:
                print(f"  [INFO] CKEditor: {e}")

            if not desc_filled:
                all_tas = page.locator('textarea.ant-input:visible')
                if all_tas.count() > 0:
                    all_tas.first.click()
                    all_tas.first.fill("")
                    all_tas.first.fill(desc[:1990])
                    print(f"  [OK] 产品描述 fallback ({min(len(desc), 1990)} chars)")

        # Bullet Points
        bullets = attrs.get("bullet_points", [])
        if bullets:
            bp_filled = 0
            for i in range(5):
                bp_ta = page.locator(f'#form_item_bulletPoints_{i}')
                if bp_ta.count() > 0:
                    val = bullets[i] if i < len(bullets) else ""
                    bp_ta.click()
                    bp_ta.fill("")
                    bp_ta.fill(val)
                    bp_filled += 1
            if bp_filled > 0:
                print(f"  [OK] Bullet Points x{bp_filled}/5")

        # ======================================================
        # 11. 关键词
        # ======================================================
        print("\n[11. 关键词]")
        search_terms = attrs.get("search_terms", "")
        if search_terms:
            if isinstance(search_terms, list):
                search_terms = " ".join(search_terms)
            search_terms = search_terms[:250]

            st_label = page.locator('label:has-text("Search Terms")').first
            if st_label.count() > 0:
                row = st_label.locator('xpath=ancestor::div[contains(@class,"ant-row")]').first
                if row.count() > 0:
                    st_ta = row.locator('textarea').first
                    if st_ta.count() > 0:
                        st_ta.click()
                        st_ta.fill("")
                        st_ta.fill(search_terms)
                        print(f"  [OK] Search Terms ({len(search_terms)} chars)")

        # ======================================================
        # 12. 运输信息
        # ======================================================
        print("\n[12. 运输信息]")
        channel_label = page.locator('label:has-text("配送渠道")').first
        if channel_label.count() > 0:
            row = channel_label.locator('xpath=ancestor::div[contains(@class,"ant-row")]').first
            if row.count() > 0:
                channel_sel = row.locator('.ant-select-selector').first
                if channel_sel.count() == 0:
                    channel_sel = row.locator('.ant-select').first
                if channel_sel.count() > 0:
                    try:
                        channel_sel.click()
                        time.sleep(0.5)
                        fbm_item = page.locator('.ant-select-dropdown:visible .ant-select-item:has-text("FBM")').first
                        if fbm_item.count() > 0:
                            fbm_item.click()
                            print("  [OK] 配送渠道 = FBM")
                    except Exception:
                        pass
        print("  [SKIP] 运费模板 -> 默认")

        # ======================================================
        # 完成
        # ======================================================
        print()
        print("=" * 50)
        print("  填写完成!")
        print("=" * 50)
        print("  请检查所有字段，确认无误后手动提交。")
        print("=" * 50)

        if web_mode:
            # Keep the visible browser session open for the employee's final
            # review.  The caller must explicitly stop the process after the
            # manual save/submit decision; this automation never clicks either.
            web_pause(
                "final_review",
                "草稿字段已填入。请人工复核、补齐类目/产品ID/图片/价格/库存后，再决定是否手动保存或提交。",
                timeout=3600,
            )
            web_done()

        try:
            page.wait_for_event("close", timeout=0)
        except Exception:
            pass


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    no_pause = "--no-pause" in sys.argv
    web_mode = "--web-mode" in sys.argv
    if len(args) < 1:
        print("用法: python filler.py '<json_attributes>' [--no-pause] [--web-mode]")
        sys.exit(1)
    try:
        attrs = json.loads(args[0])
    except json.JSONDecodeError as e:
        print(f"JSON 解析错误: {e}")
        sys.exit(1)
    try:
        fill_form(attrs, no_pause=no_pause, web_mode=web_mode)
    except Exception as exc:
        detail = f"填表流程异常: {exc}"
        print(detail, file=sys.stderr)
        traceback.print_exc()
        if web_mode:
            web_error(detail)
        sys.exit(1)

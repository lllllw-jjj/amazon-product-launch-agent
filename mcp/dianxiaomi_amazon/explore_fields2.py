"""探索 v2 — 交互式操作：点击分类选择器、查看产品ID自动获取"""
import os, time, json
from playwright.sync_api import sync_playwright

USER_DATA_DIR = os.path.join(os.path.dirname(__file__), ".browser-data")

def log(title, text, max_len=3000):
    print(f"\n{'='*60}")
    print(f"=== {title}")
    print(f"{'='*60}")
    print(text[:max_len])

with sync_playwright() as p:
    context = p.chromium.launch_persistent_context(
        user_data_dir=USER_DATA_DIR,
        headless=False,
        args=["--start-maximized"],
        no_viewport=True,
    )
    page = context.new_page()
    page.goto("https://www.dianxiaomi.com/web/amazon/add", wait_until="domcontentloaded", timeout=30000)
    page.wait_for_load_state("networkidle", timeout=30000)

    if "login" in page.url.lower():
        print("需要登录，等待中...")
        page.wait_for_url("**/web/amazon/**", timeout=300000)
        page.goto("https://www.dianxiaomi.com/web/amazon/add", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_load_state("networkidle", timeout=30000)

    time.sleep(5)
    try:
        page.wait_for_selector('input:visible', timeout=15000)
    except:
        pass
    time.sleep(2)

    # ============================================================
    # Step 1: Click the category ant-select to open the dropdown
    # ============================================================
    print("\n>>> Step 1: 点击产品分类的 ant-select...")
    cat_select = page.locator('#form_item_category').first
    if cat_select.count() > 0:
        # Actually click the ant-select-selector (the visible part)
        cat_selector = page.locator('.ant-select:has(#form_item_category) .ant-select-selector').first
        if cat_selector.count() > 0:
            cat_selector.click()
            print("已点击 ant-select-selector")
        else:
            cat_select.click(force=True)
            print("已 force-click ant-select input")
        time.sleep(2)

        # Check what dropdown appeared
        log("Step 1a: 点击后出现的下拉",
            page.evaluate("""
                () => {
                    const results = [];
                    ['ant-select-dropdown', 'ant-cascader', 'ant-tree', 'modal', 'drawer', 'picker'].forEach(kw => {
                        document.querySelectorAll(`[class*="${kw}"]`).forEach(el => {
                            const rect = el.getBoundingClientRect();
                            const style = window.getComputedStyle(el);
                            if (rect.width > 50 && style.display !== 'none' && style.visibility !== 'hidden') {
                                const cls = typeof el.className === 'string' ? el.className : '';
                                results.push({
                                    kw: kw,
                                    tag: el.tagName,
                                    class: cls.substring(0, 300),
                                    visible_text: (el.innerText || '').substring(0, 500),
                                });
                            }
                        });
                    });
                    return JSON.stringify(results, null, 2);
                }
            """))

        # Try to find and click category items in dropdown
        dropdown_items = page.locator('.ant-select-dropdown:visible .ant-select-item, .ant-select-dropdown:visible .ant-select-item-option').first
        if dropdown_items.count() > 0:
            print(f"\n找到下拉选项: {dropdown_items.count()} 个可见项")
            all_items = page.locator('.ant-select-dropdown:visible .ant-select-item-option, .ant-select-dropdown:visible .ant-select-item').all()
            for i, item in enumerate(all_items[:10]):
                print(f"  [{i}] {item.inner_text()[:80]}")
        else:
            print("\n未找到 .ant-select-item 下拉项")
            # Maybe it's a cascader or tree
            cascader = page.locator('.ant-cascader-dropdown:visible, .ant-cascader-menu:visible').first
            if cascader.count() > 0:
                print("找到 cascader!")
                print(cascader.inner_text()[:500])

        # Close dropdown by clicking elsewhere
        page.locator('body').click(position={'x': 0, 'y': 0})
        time.sleep(0.5)
    else:
        print("NOT FOUND: #form_item_category")

    # ============================================================
    # Step 2: Click the "选择分类" button
    # ============================================================
    print("\n>>> Step 2: 点击「选择分类」按钮...")
    select_btn = page.locator('button:has-text("选择分类"):visible').first
    if select_btn.count() > 0:
        select_btn.click()
        print("已点击「选择分类」按钮")
        time.sleep(2)

        log("Step 2a: 点击后出现的弹窗/下拉",
            page.evaluate("""
                () => {
                    const results = [];
                    ['modal', 'drawer', 'dialog', 'cascader', 'tree', 'picker', 'select-dropdown', 'category'].forEach(kw => {
                        document.querySelectorAll(`[class*="${kw}"]`).forEach(el => {
                            const rect = el.getBoundingClientRect();
                            const style = window.getComputedStyle(el);
                            if (rect.width > 100 && style.display !== 'none' && style.visibility !== 'hidden') {
                                const cls = typeof el.className === 'string' ? el.className : '';
                                results.push({
                                    kw: kw,
                                    tag: el.tagName,
                                    class: cls.substring(0, 300),
                                    visible_text: (el.innerText || '').substring(0, 600),
                                });
                            }
                        });
                    });
                    return JSON.stringify(results, null, 2);
                }
            """))
    else:
        print("NOT FOUND: button「选择分类」")

    # ============================================================
    # Step 3: Product ID area — find "自动获取" button
    # ============================================================
    print("\n>>> Step 3: 产品ID — 找「自动获取」相关元素...")
    log("Step 3a: 产品ID周围完整HTML",
        page.evaluate("""
            () => {
                const input = document.querySelector('input[placeholder*="Prodcut"]');
                if (!input) return 'NOT FOUND';
                const formItem = input.closest('.ant-form-item');
                if (!formItem) return 'FORM ITEM NOT FOUND';
                return formItem.innerHTML.substring(0, 3000);
            }
        """))

    # Find auto-fetch button
    auto_btn = page.locator('button:has-text("自动获取"), span:has-text("自动获取"), a:has-text("自动获取")').first
    if auto_btn.count() > 0:
        print(f"\n找到「自动获取」元素: {auto_btn.inner_text()[:50]}")
    else:
        print("\nNOT FOUND: 「自动获取」")

    # Also look for anything clickable near the product ID input
    log("Step 3b: 产品ID — form-item 中所有按钮和可点击元素",
        page.evaluate("""
            () => {
                const input = document.querySelector('input[placeholder*="Prodcut"]');
                if (!input) return 'NOT FOUND';
                const formItem = input.closest('.ant-form-item');
                if (!formItem) return 'NOT FOUND';
                const clickables = formItem.querySelectorAll('button, a, span[onclick], [role="button"], .ant-btn');
                const results = [];
                clickables.forEach(el => {
                    const rect = el.getBoundingClientRect();
                    const cls = typeof el.className === 'string' ? el.className : '';
                    results.push({
                        tag: el.tagName,
                        class: cls.substring(0, 150),
                        text: (el.innerText || '').trim().substring(0, 100),
                        visible: rect.width > 0,
                    });
                });
                return JSON.stringify(results, null, 2);
            }
        """))

    # ============================================================
    # Step 4: 物品状况 — try clicking the select
    # ============================================================
    print("\n>>> Step 4: 物品状况 — 点击 select...")
    # Find the form item with "物品状况" label
    cond_items = page.locator('.ant-form-item:has-text("物品状况")').first
    if cond_items.count() > 0:
        cond_selector = cond_items.locator('.ant-select-selector').first
        if cond_selector.count() > 0:
            cond_selector.click()
            print("已点击物品状况 select")
            time.sleep(1.5)

            log("Step 4a: 物品状况下拉选项",
                page.evaluate("""
                    () => {
                        const dropdowns = document.querySelectorAll('.ant-select-dropdown:not(.ant-select-dropdown-hidden)');
                        const results = [];
                        dropdowns.forEach(d => {
                            results.push({
                                class: (typeof d.className === 'string' ? d.className : '').substring(0, 200),
                                text: (d.innerText || '').substring(0, 500),
                            });
                        });
                        return JSON.stringify(results, null, 2);
                    }
                """))

            # List all visible dropdown items
            items = page.locator('.ant-select-dropdown:visible .ant-select-item-option, .ant-select-dropdown:visible .ant-select-item').all()
            print(f"可见选项: {len(items)}")
            for item in items:
                print(f"  - {item.inner_text()[:80]}")
        else:
            print("物品状况没有 .ant-select-selector")
    else:
        print("NOT FOUND: 物品状况 form-item")

    # ============================================================
    # Step 5: 检查页面是否有折叠面板（更多属性）
    # ============================================================
    log("Step 5: 所有 ant-collapse 面板",
        page.evaluate("""
            () => {
                const results = [];
                document.querySelectorAll('.ant-collapse-item, .ant-collapse-header, .ant-collapse-content').forEach((el, i) => {
                    const rect = el.getBoundingClientRect();
                    const cls = typeof el.className === 'string' ? el.className : '';
                    results.push({
                        index: i,
                        tag: el.tagName,
                        class: cls.substring(0, 200),
                        text: (el.innerText || '').substring(0, 300),
                        visible: rect.width > 0,
                        height: rect.height,
                    });
                });
                return JSON.stringify(results, null, 2);
            }
        """))

    # ============================================================
    # Step 6: 尝试填写产品标题让"自动识别产品分类"可用
    # ============================================================
    print("\n>>> Step 6: 先填写产品标题和品牌...")
    title_input = page.locator('input[placeholder="请输入"]').first
    if title_input.count() > 0:
        title_input.fill("Wireless Bluetooth Earbuds Noise Cancelling IPX7 Waterproof 40H Playtime")
        print("已填写产品标题")
        time.sleep(1)

    # 点击"自动识别产品分类"
    auto_cat_btn = page.locator('button:has-text("自动识别产品分类"):visible').first
    if auto_cat_btn.count() > 0:
        print("找到「自动识别产品分类」按钮，点击...")
        auto_cat_btn.click()
        time.sleep(3)

        # Check what changed
        log("Step 6a: 自动识别后的页面变化",
            page.evaluate("""
                () => {
                    const catList = document.querySelector('.category-list');
                    const catSelect = document.querySelector('#form_item_category');
                    const results = {
                        categoryList_text: catList ? catList.innerText : 'N/A',
                        categorySelect_value: catSelect ? catSelect.value : 'N/A',
                    };
                    // Check if any modal/drawer appeared
                    document.querySelectorAll('[class*="modal"], [class*="drawer"], [class*="dialog"]').forEach(el => {
                        const rect = el.getBoundingClientRect();
                        if (rect.width > 100) {
                            results.modal_text = (el.innerText || '').substring(0, 500);
                            results.modal_class = typeof el.className === 'string' ? el.className : '';
                        }
                    });
                    return JSON.stringify(results, null, 2);
                }
            """))
    else:
        print("NOT FOUND: 「自动识别产品分类」按钮")

    print("\n\n浏览器保持打开。完成后关闭窗口。")
    try:
        page.wait_for_event("close", timeout=120000)
    except:
        pass
    context.close()

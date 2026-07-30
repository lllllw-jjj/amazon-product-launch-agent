# -*- coding: utf-8 -*-
"""自上而下逐步探索 — 按依赖顺序填写"""
import os, time, json, sys
from playwright.sync_api import sync_playwright

USER_DATA_DIR = os.path.join(os.path.dirname(__file__), ".browser-data")

def snapshot(page):
    return page.evaluate("""
        () => {
            const results = [];
            document.querySelectorAll('.ant-form-item').forEach((el, i) => {
                const rect = el.getBoundingClientRect();
                if (rect.height < 5) return;
                const labelEl = el.querySelector('.ant-form-item-label label');
                const label = labelEl ? labelEl.innerText.trim().substring(0, 60) : '';
                const labelClass = labelEl ? (typeof labelEl.className === 'string' ? labelEl.className : '') : '';
                const requiredByClass = labelClass.includes('ant-form-item-required');
                const inputs = el.querySelectorAll('input:not([type="hidden"]):not([aria-hidden="true"])');
                const selects = el.querySelectorAll('.ant-select-selector');
                const textareas = el.querySelectorAll('textarea');
                const buttons = el.querySelectorAll('button:not(.ant-btn-icon-only)');
                const disabled = el.querySelector('[disabled], .ant-select-disabled, .ant-input-disabled, input[disabled]');
                results.push({
                    idx: i,
                    label: label,
                    required: requiredByClass,
                    disabled: !!disabled,
                    inputs: Array.from(inputs).map(ip => ({
                        placeholder: ip.placeholder || '',
                        name: ip.name || '',
                        id: ip.id || '',
                        readonly: ip.readOnly || false,
                    })),
                    hasSelect: selects.length > 0,
                    hasTextarea: textareas.length > 0,
                    buttons: Array.from(buttons).map(b => b.innerText.trim().substring(0, 60)),
                });
            });
            return results;
        }
    """)

def print_snapshot(page, title):
    print(f"\n--- {title} ---")
    s = snapshot(page)
    for item in s:
        req = '[REQ]' if item['required'] else '     '
        dis = ' [DISABLED]' if item['disabled'] else ''
        print(f"{req} [{item['idx']}] {item['label']}{dis}")
        if item['inputs']:
            for ip in item['inputs']:
                readonly = ' [READONLY]' if ip['readonly'] else ''
                print(f"       input: placeholder='{ip['placeholder']}' name='{ip['name']}' id='{ip['id']}'{readonly}")
        if item['buttons']:
            print(f"       buttons: {item['buttons']}")
        if item['hasSelect']:
            print(f"       has ant-select")
    return s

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
        print("Login needed, waiting...")
        page.wait_for_url("**/web/amazon/**", timeout=300000)
        page.goto("https://www.dianxiaomi.com/web/amazon/add", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_load_state("networkidle", timeout=30000)

    time.sleep(5)
    try:
        page.wait_for_selector('input:visible', timeout=15000)
    except:
        pass
    time.sleep(2)

    print_snapshot(page, "Step 0: Initial form state")

    # ================================================================
    # Step 1: 店铺账号
    # ================================================================
    print("\n========== Step 1: 店铺账号 ==========")
    # Find the first ant-select (should be store account)
    store_select = page.locator('.ant-select-selector').first
    if store_select.count() > 0:
        store_select.click()
        time.sleep(1)
        # Select first store
        first_store = page.locator('.ant-select-dropdown:visible .ant-select-item-option, .ant-select-dropdown:visible .ant-select-item').first
        if first_store.count() > 0:
            text = first_store.inner_text()
            first_store.click()
            print(f"Selected store: {text[:80]}")
            time.sleep(1)
        else:
            print("No store dropdown items found")
    else:
        print("No ant-select found for store")

    # ================================================================
    # Step 2: 站点选择
    # ================================================================
    print("\n========== Step 2: 站点选择 ==========")
    # Site select - likely the 2nd ant-select or has id form_item_site
    site_select = page.locator('#form_item_site').first
    if site_select.count() > 0:
        # Click the ant-select-selector around it
        site_selector = page.locator('.ant-select:has(#form_item_site) .ant-select-selector').first
        if site_selector.count() > 0:
            site_selector.click()
            time.sleep(1)
            # Select first site (probably US)
            first_site = page.locator('.ant-select-dropdown:visible .ant-select-item-option, .ant-select-dropdown:visible .ant-select-item').first
            if first_site.count() > 0:
                text = first_site.inner_text()
                first_site.click()
                print(f"Selected site: {text[:80]}")
                time.sleep(1)
    else:
        print("#form_item_site not found, trying 2nd ant-select")
        all_selectors = page.locator('.ant-select-selector').all()
        if len(all_selectors) >= 2:
            all_selectors[1].click()
            time.sleep(1)
            first_site = page.locator('.ant-select-dropdown:visible .ant-select-item-option, .ant-select-dropdown:visible .ant-select-item').first
            if first_site.count() > 0:
                text = first_site.inner_text()
                first_site.click()
                print(f"Selected site (2nd selector): {text[:80]}")
                time.sleep(1)

    time.sleep(1.5)
    print_snapshot(page, "After store + site selection")

    # ================================================================
    # Step 3: 产品标题
    # ================================================================
    print("\n========== Step 3: 产品标题 ==========")
    title_input = page.locator('input[placeholder="请输入"]').first
    if title_input.count() > 0:
        title_input.fill("Wireless Bluetooth 5.3 Earbuds Noise Cancelling IPX7 Waterproof Black")
        print("Filled product title")
        time.sleep(1.5)

    print_snapshot(page, "After product title")

    # ================================================================
    # Step 4: 产品分类 — now should be enabled
    # ================================================================
    print("\n========== Step 4: 产品分类 ==========")
    cat_html = page.evaluate("""
        () => {
            const el = document.querySelector('#form_item_category');
            if (!el) return 'form_item_category NOT FOUND';
            const formItem = el.closest('.ant-form-item');
            if (!formItem) return 'form-item NOT FOUND';
            const select = formItem.querySelector('.ant-select');
            const buttons = Array.from(formItem.querySelectorAll('button')).map(b => ({
                text: b.innerText.trim(),
                class: typeof b.className === 'string' ? b.className.substring(0, 100) : '',
            }));
            return {
                selectClass: select ? (typeof select.className === 'string' ? select.className.substring(0, 250) : '') : 'NO SELECT',
                selectDisabled: select ? select.classList.contains('ant-select-disabled') : false,
                buttons: buttons,
            };
        }
    """)
    print(json.dumps(cat_html, indent=2, ensure_ascii=False))

    # Click the "选择分类" button
    cat_btn = page.locator('button:has-text("选择分类"):visible').first
    if cat_btn.count() > 0:
        print("Clicking [选择分类] button...")
        cat_btn.click()
        time.sleep(3)

        # Check for modal/drawer
        modal_data = page.evaluate("""
            () => {
                const results = [];
                document.querySelectorAll('.ant-modal, .ant-modal-content, .ant-drawer, .ant-drawer-content').forEach(el => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width > 100) {
                        results.push({
                            tag: el.tagName,
                            class: (typeof el.className === 'string' ? el.className : '').substring(0, 300),
                            innerText: el.innerText.substring(0, 1000),
                        });
                    }
                });
                return results;
            }
        """)
        print(f"Modal/drawer count: {len(modal_data)}")
        for m in modal_data:
            print(f"\n  [{m['tag']}] {m['class'][:200]}")
            print(f"  Text: {m['innerText'][:600]}")

        # Search for tree nodes or cascader items in modal
        tree_items = page.locator('.ant-modal:visible .ant-tree-treenode, .ant-modal:visible [class*="tree-"], .ant-modal:visible .ant-cascader-menu-item').all()
        print(f"\nTree/cascader items in modal: {len(tree_items)}")
        for i, item in enumerate(tree_items[:20]):
            print(f"  [{i}] {item.inner_text()[:120]}")
    else:
        print("[选择分类] button NOT FOUND or not visible")

    print("\n\nDone. Browser stays open.")
    try:
        page.wait_for_event("close", timeout=120000)
    except:
        pass
    context.close()

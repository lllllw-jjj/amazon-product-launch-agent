# -*- coding: utf-8 -*-
"""深入探索：分类Modal交互、分类选择后的产品属性、物品状况选项"""
import os, time, json
from playwright.sync_api import sync_playwright

USER_DATA_DIR = os.path.join(os.path.dirname(__file__), ".browser-data")

def print_snapshot(page, title):
    print(f"\n--- {title} ---")
    data = page.evaluate("""
        () => {
            const results = [];
            document.querySelectorAll('.ant-form-item').forEach((el, i) => {
                const rect = el.getBoundingClientRect();
                if (rect.height < 5) return;
                const labelEl = el.querySelector('.ant-form-item-label label');
                const label = labelEl ? labelEl.innerText.trim().substring(0, 60) : '';
                const inputs = el.querySelectorAll('input:not([type="hidden"]):not([aria-hidden="true"])');
                const selects = el.querySelectorAll('.ant-select-selector');
                const disabled = el.querySelector('[disabled], .ant-select-disabled, .ant-input-disabled, input[disabled]');
                results.push({
                    idx: i,
                    label: label,
                    disabled: !!disabled,
                    inputs: Array.from(inputs).filter(ip => {
                        const rect2 = ip.getBoundingClientRect();
                        return rect2.width > 0 && rect2.height > 0;
                    }).map(ip => ({
                        placeholder: ip.placeholder || '',
                        name: ip.name || '',
                        id: ip.id || '',
                        readonly: ip.readOnly || false,
                    })),
                    hasSelect: selects.length > 0,
                });
            });
            return results;
        }
    """)
    for item in data:
        dis = ' [DISABLED/READONLY]' if item['disabled'] else ''
        print(f"  [{item['idx']}] {item['label']}{dis}")
        for ip in item['inputs']:
            ro = ' [RO]' if ip['readonly'] else ''
            print(f"       input: '{ip['placeholder']}' name='{ip['name']}' id='{ip['id']}'{ro}")
        if item['hasSelect']:
            print(f"       has ant-select")
    return data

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

    # --- Setup: fill store, site, title ---
    print("=== Setup: Fill store, site, title ===")
    page.locator('.ant-select-selector').first.click()
    time.sleep(0.8)
    page.locator('.ant-select-dropdown:visible .ant-select-item-option, .ant-select-dropdown:visible .ant-select-item').first.click()
    time.sleep(1)

    page.locator('.ant-select:has(#form_item_site) .ant-select-selector').first.click()
    time.sleep(0.8)
    page.locator('.ant-select-dropdown:visible .ant-select-item-option, .ant-select-dropdown:visible .ant-select-item').first.click()
    time.sleep(1)

    page.locator('input[placeholder="请输入"]').first.fill("Wireless Bluetooth 5.3 Earbuds Noise Cancelling IPX7 Waterproof Black")
    time.sleep(1.5)

    # ================================================================
    # Part A: Deep dive into category modal
    # ================================================================
    print("\n\n========== PART A: 分类 Modal 深入探索 ==========")
    page.locator('button:has-text("选择分类"):visible').first.click()
    time.sleep(2.5)

    # Get modal structure in detail
    modal_info = page.evaluate("""
        () => {
            const modal = document.querySelector('.ant-modal');
            if (!modal) return {error: 'no modal'};
            // Get all major sections
            const tabs = Array.from(modal.querySelectorAll('.ant-tabs-tab')).map(t => t.innerText.trim());
            const buttons = Array.from(modal.querySelectorAll('button')).map(b => ({
                text: b.innerText.trim(),
                class: (typeof b.className === 'string' ? b.className : '').substring(0, 100),
            }));
            // Category list items
            const listItems = Array.from(modal.querySelectorAll('.ant-modal-body [class*="item"], .ant-modal-body li, .ant-modal-body [class*="option"], .ant-modal-body [class*="list"] > *')).map(el => ({
                tag: el.tagName,
                class: (typeof el.className === 'string' ? el.className : '').substring(0, 120),
                text: el.innerText.substring(0, 80),
            }));
            // The whole body HTML for analysis
            const bodyHTML = modal.querySelector('.ant-modal-body')?.innerHTML?.substring(0, 5000) || 'no body';
            return {tabs, buttons, listItems: listItems.slice(0, 20), bodyHTML};
        }
    """)
    print(f"Tabs: {modal_info.get('tabs')}")
    print(f"Buttons: {modal_info.get('buttons')}")
    print(f"List items: {json.dumps(modal_info.get('listItems', []), indent=2, ensure_ascii=False)}")
    print(f"\nBody HTML (first 3000 chars):\n{modal_info.get('bodyHTML', '')[:3000]}")

    # Try clicking the first category (Electronics)
    print("\n>>> Trying to click 'Electronics' category...")
    electronics = page.locator('.ant-modal:visible').locator('text=Electronics').first
    if electronics.count() > 0:
        electronics.click()
        time.sleep(2)
        # See what changed
        modal2 = page.evaluate("""
            () => {
                const modal = document.querySelector('.ant-modal');
                if (!modal) return {error: 'no modal'};
                return {
                    bodyText: modal.innerText.substring(0, 2000),
                    bodyHTML: modal.querySelector('.ant-modal-body')?.innerHTML?.substring(0, 5000) || '',
                };
            }
        """)
        print(f"After clicking Electronics:\n{modal2['bodyText'][:1500]}")
        print(f"\nBody HTML:\n{modal2['bodyHTML'][:3000]}")
    else:
        print("Electronics NOT FOUND in modal")

    # Check if there's a search/filter input in the modal
    search_input = page.locator('.ant-modal:visible input[placeholder*="搜索"], .ant-modal:visible input[placeholder*="search"], .ant-modal:visible input[placeholder*="Search"]').first
    if search_input.count() > 0:
        print(f"\nFound search input: placeholder='{search_input.get_attribute('placeholder')}'")
        search_input.fill("Headphones")
        time.sleep(1.5)
        after_search = page.evaluate("""
            () => {
                const modal = document.querySelector('.ant-modal');
                if (!modal) return 'no modal';
                return modal.innerText.substring(0, 1500);
            }
        """)
        print(f"After searching 'Headphones':\n{after_search[:1000]}")
    else:
        print("\nNo search input in modal")

    # Close modal
    close_btn = page.locator('.ant-modal:visible button:has-text("关闭")').first
    if close_btn.count() > 0:
        close_btn.click()
        time.sleep(1)
        print("Modal closed")

    # ================================================================
    # Part B: Try "自动识别产品分类" button
    # ================================================================
    print("\n\n========== PART B: 自动识别产品分类 ==========")
    auto_btn = page.locator('button:has-text("自动识别产品分类"):visible').first
    if auto_btn.count() > 0:
        auto_btn.click()
        time.sleep(4)
        cat_result = page.evaluate("""
            () => {
                const formItem = document.querySelector('#form_item_category')?.closest('.ant-form-item');
                const categoryList = document.querySelector('.category-list');
                return {
                    selectValue: document.querySelector('#form_item_category')?.value || '',
                    categoryListText: categoryList?.innerText || '',
                    formItemInnerText: formItem?.innerText?.substring(0, 300) || '',
                };
            }
        """)
        print(f"Auto-recognition result:\n{json.dumps(cat_result, indent=2, ensure_ascii=False)}")

    # ================================================================
    # Part C: Check 产品ID and 价格, 物品状况
    # ================================================================
    print("\n\n========== PART C: 产品ID / 价格 / 物品状况 当前状态 ==========")
    print_snapshot(page, "After category auto-recognition")

    # 价格: test fill directly
    print("\n>>> Testing 价格 fill...")
    price_input = page.locator('input[name="price"]').first
    if price_input.count() > 0:
        try:
            price_input.fill("39.99")
            print("Price filled: 39.99")
        except Exception as e:
            print(f"Price fill failed: {e}")
    else:
        print("Price input NOT FOUND")

    # 物品状况: check select state
    print("\n>>> 物品状况 select state...")
    cond_html = page.evaluate("""
        () => {
            const items = document.querySelectorAll('.ant-form-item');
            for (const item of items) {
                const text = item.innerText;
                if (text.includes('物品状况') || text.includes('Condition')) {
                    const select = item.querySelector('.ant-select');
                    const input = item.querySelector('input');
                    return {
                        selectClass: select ? (typeof select.className === 'string' ? select.className : '') : 'NO SELECT',
                        selectDisabled: select ? select.classList.contains('ant-select-disabled') : null,
                        inputId: input ? input.id : 'NO INPUT',
                        inputReadonly: input ? input.readOnly : null,
                    };
                }
            }
            return 'NOT FOUND';
        }
    """)
    print(json.dumps(cond_html, indent=2, ensure_ascii=False))

    # ================================================================
    # Part D: Search for "属性" after category
    # ================================================================
    print("\n\n========== PART D: 产品属性区域 ==========")
    attr_info = page.evaluate("""
        () => {
            const results = [];
            // Look for any element containing '属性' text
            document.querySelectorAll('.ant-form-item, .ant-card, .ant-collapse, .ant-collapse-panel, [class*="attribute"], [class*="property"]').forEach(el => {
                const text = (el.innerText || '').substring(0, 300);
                if (text.includes('属性') || text.includes('规格') || text.includes('Attribute') || text.includes('Spec')) {
                    const rect = el.getBoundingClientRect();
                    results.push({
                        tag: el.tagName,
                        class: (typeof el.className === 'string' ? el.className : '').substring(0, 200),
                        text: text,
                        visible: rect.width > 0 && rect.height > 10,
                    });
                }
            });
            return results;
        }
    """)
    print(f"Found {len(attr_info)} attribute-related elements:")
    for a in attr_info:
        print(f"  [{a['tag']}] visible={a['visible']} class={a['class'][:150]}")
        print(f"    text: {a['text'][:250]}")

    # Also look at entire page for any new sections
    print("\n>>> All visible collapse panels:")
    collapse_info = page.evaluate("""
        () => {
            const results = [];
            document.querySelectorAll('.ant-collapse-item').forEach((el, i) => {
                const rect = el.getBoundingClientRect();
                results.push({
                    idx: i,
                    header: el.querySelector('.ant-collapse-header')?.innerText?.trim().substring(0, 100) || '',
                    content: el.querySelector('.ant-collapse-content')?.innerText?.trim().substring(0, 300) || '',
                    visible: rect.width > 0,
                });
            });
            return results;
        }
    """)
    for c in collapse_info:
        print(f"  [{c['idx']}] header='{c['header']}' visible={c['visible']}")
        print(f"       content: {c['content'][:200]}")

    print("\n\nDone. Browser stays open.")
    try:
        page.wait_for_event("close", timeout=120000)
    except:
        pass
    context.close()

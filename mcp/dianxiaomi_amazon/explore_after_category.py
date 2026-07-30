# -*- coding: utf-8 -*-
"""用搜索找 Headphones 正确分类并选择，观察产品属性"""
import os, time, json
from playwright.sync_api import sync_playwright

USER_DATA_DIR = os.path.join(os.path.dirname(__file__), ".browser-data")

def print_form(page, title):
    print(f"\n--- {title} ---")
    data = page.evaluate("""
        () => {
            const results = [];
            document.querySelectorAll('.ant-form-item').forEach((el, i) => {
                const rect = el.getBoundingClientRect();
                if (rect.height < 5) return;
                const labelEl = el.querySelector('.ant-form-item-label label');
                const label = labelEl ? labelEl.innerText.trim().substring(0, 80) : '';
                const inputs = el.querySelectorAll('input:not([type="hidden"]):not([aria-hidden="true"])');
                const disabled = el.querySelector('[disabled], .ant-select-disabled, .ant-input-disabled, input[disabled]');
                if (!label && !disabled && inputs.length === 0) return;
                results.push({
                    idx: i,
                    label: label,
                    disabled: !!disabled,
                    inputs: Array.from(inputs).filter(ip => {
                        const r = ip.getBoundingClientRect();
                        return r.width > 0 && r.height > 0;
                    }).map(ip => ({
                        placeholder: ip.placeholder || '',
                        name: ip.name || '',
                        id: ip.id || '',
                        readonly: ip.readOnly || false,
                    })),
                });
            });
            return results;
        }
    """)
    for item in data:
        dis = ' [DISABLED]' if item['disabled'] else ''
        for ip in item['inputs']:
            r = ' [RO]' if ip['readonly'] else ''
            print(f"  [{item['idx']}] {item['label']}{dis} | '{ip['placeholder']}' name='{ip['name']}'{r}")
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
    try: page.wait_for_selector('input:visible', timeout=15000)
    except: pass
    time.sleep(2)

    # Setup
    print("=== Setup ===")
    page.locator('.ant-select-selector').first.click(); time.sleep(0.8)
    page.locator('.ant-select-dropdown:visible .ant-select-item-option, .ant-select-dropdown:visible .ant-select-item').first.click(); time.sleep(1)
    page.locator('.ant-select:has(#form_item_site) .ant-select-selector').first.click(); time.sleep(0.8)
    page.locator('.ant-select-dropdown:visible .ant-select-item-option, .ant-select-dropdown:visible .ant-select-item').first.click(); time.sleep(1)
    page.locator('input[placeholder="请输入"]').first.fill("Wireless Bluetooth 5.3 Earbuds Noise Cancelling IPX7 Waterproof Black")
    time.sleep(1.5)

    # Open category modal
    page.locator('button:has-text("选择分类"):visible').first.click()
    time.sleep(2)

    # Use search to find Headphones or Earbuds
    print("\n>>> Searching for 'Headphones' in category modal...")
    search_input = page.locator('.ant-modal:visible input[name="searchCategory"]').first
    if search_input.count() > 0:
        search_input.fill("Headphones")
        time.sleep(0.5)
        # Click search button
        page.locator('.ant-modal:visible button:has-text("搜索")').first.click()
        time.sleep(2)

        modal_text = page.evaluate("() => document.querySelector('.ant-modal')?.innerText?.substring(0, 3000) || 'no modal'")
        print(f"Search results:\n{modal_text[:2000]}")

        # Look for clickable category items
        items = page.locator('.ant-modal:visible .categories-item-name:visible').all()
        print(f"\nVisible category items: {len(items)}")
        for i, item in enumerate(items):
            print(f"  [{i}] {item.inner_text()[:100]}")
    else:
        print("Search input NOT FOUND")

    # Search for "Earbuds" instead
    print("\n>>> Searching for 'Earbuds'...")
    search_input = page.locator('.ant-modal:visible input[name="searchCategory"]').first
    if search_input.count() > 0:
        search_input.fill("")
        time.sleep(0.3)
        search_input.fill("Earbuds")
        time.sleep(0.5)
        page.locator('.ant-modal:visible button:has-text("搜索")').first.click()
        time.sleep(2)

        modal_text = page.evaluate("() => document.querySelector('.ant-modal')?.innerText?.substring(0, 3000) || 'no modal'")
        print(f"Search results:\n{modal_text[:2000]}")

        items = page.locator('.ant-modal:visible .categories-item-name:visible').all()
        print(f"\nVisible category items: {len(items)}")
        for i, item in enumerate(items[:20]):
            print(f"  [{i}] {item.inner_text()[:100]}")
    else:
        print("Search input NOT FOUND")

    # Try "Headphones" with different spelling or "Earphone"
    print("\n>>> Searching for 'Earphone'...")
    search_input = page.locator('.ant-modal:visible input[name="searchCategory"]').first
    if search_input.count() > 0:
        search_input.fill("")
        time.sleep(0.3)
        search_input.fill("Earphone")
        time.sleep(0.5)
        page.locator('.ant-modal:visible button:has-text("搜索")').first.click()
        time.sleep(2)

        modal_text = page.evaluate("() => document.querySelector('.ant-modal')?.innerText?.substring(0, 3000) || 'no modal'")
        print(f"Search results:\n{modal_text[:2000]}")

        items = page.locator('.ant-modal:visible .categories-item-name:visible').all()
        print(f"\nVisible category items: {len(items)}")
        for i, item in enumerate(items[:20]):
            print(f"  [{i}] {item.inner_text()[:100]}")
    else:
        print("Search input NOT FOUND")

    # Try clearing search and going back to browse mode
    # Check if there's a clear/back button
    print("\n>>> Clearing search, trying to browse manually from Electronics...")
    # Check for clear button
    clear_btn = page.locator('.ant-modal:visible .ant-select-clear, .ant-modal:visible [class*="clear"]').first
    if clear_btn.count() > 0:
        clear_btn.click()
        time.sleep(1)

    # Switch back to "所有类目"
    all_cat = page.locator('.ant-modal:visible .ant-select-selection-item:has-text("所有类目")').first
    if all_cat.count() > 0:
        all_cat.click()
        time.sleep(1)

    # Try clicking back to Electronics
    page.locator('.ant-modal:visible .categories-item-name:has-text("Electronics"):visible').first.click()
    time.sleep(1)
    print("Re-clicked Electronics")

    # Look at subcategories more carefully
    sub_items = page.locator('.ant-modal:visible .categories-item-name:visible').all()
    print(f"\nSub-items under Electronics: {len(sub_items)}")
    for i, item in enumerate(sub_items[:30]):
        print(f"  [{i}] {item.inner_text()[:100]}")

    # Maybe "Headphones" is under "Home Audio" or "Cell Phones & Accessories"
    print("\n>>> Trying 'Cell Phones & Accessories'...")
    cell = page.locator('.ant-modal:visible .categories-item-name:has-text("Cell Phones & Accessories"):visible').first
    if cell.count() > 0:
        cell.click()
        time.sleep(1.5)
        sub2 = page.locator('.ant-modal:visible .categories-item-name:visible').all()
        print(f"Sub-items: {len(sub2)}")
        for i, item in enumerate(sub2[:20]):
            print(f"  [{i}] {item.inner_text()[:100]}")

    # Try "Home Audio"
    print("\n>>> Back to Electronics, then 'Home Audio'...")
    page.locator('.ant-modal:visible .categories-item-name:has-text("Electronics"):visible').first.click()
    time.sleep(1)

    home_audio = page.locator('.ant-modal:visible .categories-item-name:has-text("Home Audio"):visible').first
    if home_audio.count() > 0:
        home_audio.click()
        time.sleep(1.5)
        sub3 = page.locator('.ant-modal:visible .categories-item-name:visible').all()
        print(f"Sub-items: {len(sub3)}")
        for i, item in enumerate(sub3[:20]):
            print(f"  [{i}] {item.inner_text()[:100]}")
    else:
        print("Home Audio NOT FOUND")

    print("\n\nDone. Browser stays open.")
    try:
        page.wait_for_event("close", timeout=120000)
    except:
        pass
    context.close()

"""探索 店小秘 Amazon 刊登页面的关键字段"""
import os, time, json
from playwright.sync_api import sync_playwright

USER_DATA_DIR = os.path.join(os.path.dirname(__file__), ".browser-data")

def log(title, html, max_len=2000):
    print(f"\n{'='*60}")
    print(f"=== {title}")
    print(f"{'='*60}")
    print(html[:max_len])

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

    # 展开更多属性
    more_btn = page.locator('.ant-collapse-header:visible').first
    if more_btn.count() > 0:
        more_btn.click()
        time.sleep(1.5)
        print("已展开更多属性")

    # ============================================================
    # 1. 探索 产品分类
    # ============================================================
    log("1. 产品分类 — 完整 category-list DOM 树",
        page.evaluate("""
            () => {
                const el = document.querySelector('.category-list');
                if (!el) return 'NOT FOUND';
                // 向上走 4 层
                let html = '';
                let cur = el;
                for (let i = 0; i < 5 && cur; i++) {
                    const tag = cur.tagName;
                    const cls = typeof cur.className === 'string' ? cur.className : '';
                    html += `\\n--- LEVEL ${i} <${tag}> class="${cls.substring(0,150)}" ---\\n`;
                    html += cur.innerHTML.substring(0, 3000);
                    cur = cur.parentElement;
                }
                return html;
            }
        """))

    # 检查 category-list 附近所有可点击元素
    log("1b. 产品分类 — 附近可点击元素",
        page.evaluate("""
            () => {
                const el = document.querySelector('.category-list');
                if (!el) return 'NOT FOUND';
                const formItem = el.closest('.ant-form-item');
                if (!formItem) return 'FORM ITEM NOT FOUND';
                const clickables = formItem.querySelectorAll('a, button, [role="button"], .ant-select, .ant-btn, span[onclick], div[onclick]');
                const results = [];
                clickables.forEach(c => {
                    const rect = c.getBoundingClientRect();
                    const cls = typeof c.className === 'string' ? c.className : '';
                    results.push({
                        tag: c.tagName,
                        class: cls.substring(0, 150),
                        text: (c.innerText || '').trim().substring(0, 100),
                        visible: rect.width > 0 && rect.height > 0,
                    });
                });
                return JSON.stringify(results, null, 2);
            }
        """))

    # 尝试找"选择分类"按钮/链接
    log("1c. 产品分类 — 页面上所有含'选择分类'或'分类'的可点击元素",
        page.evaluate("""
            () => {
                const results = [];
                const walker = document.createTreeWalker(
                    document.body,
                    NodeFilter.SHOW_ELEMENT,
                    null,
                    false
                );
                let node;
                while (node = walker.nextNode()) {
                    const text = (node.innerText || '').trim();
                    if ((text.includes('选择分类') || text === '分类') && node.children.length === 0) {
                        let cur = node;
                        for (let i = 0; i < 5; i++) {
                            const cls = typeof cur.className === 'string' ? cur.className : '';
                            const rect = cur.getBoundingClientRect();
                            if (rect.width > 0 && rect.height > 0) {
                                results.push({
                                    tag: cur.tagName,
                                    class: cls.substring(0, 150),
                                    text: (cur.innerText || '').trim().substring(0, 100),
                                    html: cur.outerHTML.substring(0, 400),
                                });
                                break;
                            }
                            cur = cur.parentElement;
                        }
                    }
                }
                return JSON.stringify(results.slice(0, 20), null, 2);
            }
        """))

    # 尝试点击 category-list
    print("\n>>> 尝试点击 category-list...")
    cat = page.locator('.category-list').first
    if cat.count() > 0:
        cat.click(force=True)
        time.sleep(2)

    # 检查是否弹出了选择器
    log("1d. 产品分类 — 点击后出现的弹窗/下拉",
        page.evaluate("""
            () => {
                const results = [];
                const keywords = ['modal', 'drawer', 'dialog', 'tree', 'cascader', 'picker', 'category', 'select-dropdown', 'popover', 'popup'];
                keywords.forEach(kw => {
                    document.querySelectorAll(`[class*="${kw}"]`).forEach(el => {
                        const rect = el.getBoundingClientRect();
                        const style = window.getComputedStyle(el);
                        if (rect.width > 50 && rect.height > 50 &&
                            style.display !== 'none' && style.visibility !== 'hidden') {
                            const cls = typeof el.className === 'string' ? el.className : '';
                            results.push({
                                kw: kw,
                                tag: el.tagName,
                                class: cls.substring(0, 250),
                                text: (el.innerText || '').substring(0, 400),
                            });
                        }
                    });
                });
                return JSON.stringify(results.slice(0, 30), null, 2);
            }
        """))

    # ============================================================
    # 2. 探索 产品ID — Prodcut ID 字段
    # ============================================================
    log("2. 产品ID — 所有包含 'Prodcut ID' 或 'Product ID' 的元素",
        page.evaluate("""
            () => {
                const results = [];
                const walker = document.createTreeWalker(
                    document.body,
                    NodeFilter.SHOW_ELEMENT,
                    null,
                    false
                );
                let node;
                while (node = walker.nextNode()) {
                    const text = (node.innerText || '').trim();
                    if ((text.includes('Prodcut ID') || text.includes('Product ID') || text.includes('产品ID') || text.includes('productId'))
                        && node.children.length === 0) {
                        let cur = node;
                        for (let i = 0; i < 6; i++) {
                            const cls = typeof cur.className === 'string' ? cur.className : '';
                            const rect = cur.getBoundingClientRect();
                            if (rect.width > 0 && rect.height > 0) {
                                results.push({
                                    tag: cur.tagName,
                                    class: cls.substring(0, 150),
                                    text: text.substring(0, 100),
                                    html: cur.outerHTML.substring(0, 500),
                                });
                                break;
                            }
                            cur = cur.parentElement;
                        }
                    }
                }
                return JSON.stringify(results.slice(0, 20), null, 2);
            }
        """))

    # 同时找 'prodcut' 相关的 input（可能是拼写错误的产品ID字段）
    log("2b. 产品ID — placeholder 含 'Prodcut' 或 'Product' 的 input",
        page.evaluate("""
            () => {
                const results = [];
                document.querySelectorAll('input').forEach(el => {
                    const ph = (el.placeholder || '').toLowerCase();
                    if (ph.includes('prodcut') || ph.includes('product') || ph.includes('gtin') || ph.includes('upc') || ph.includes('ean')) {
                        const rect = el.getBoundingClientRect();
                        if (rect.width > 0) {
                            results.push({
                                placeholder: el.placeholder,
                                name: el.name,
                                id: el.id,
                                type: el.type,
                                class: typeof el.className === 'string' ? el.className.substring(0, 120) : '',
                                nearbyLabel: ((el.closest('.ant-form-item') || {}).innerText || '').substring(0, 100),
                            });
                        }
                    }
                });
                return JSON.stringify(results, null, 2);
            }
        """))

    # ============================================================
    # 3. 探索 产品属性 — 依赖分类选择后才能出现的字段
    # ============================================================
    log("3. 产品属性 — 当前页面状态（分类选择前）",
        page.evaluate("""
            () => {
                // 找所有包含 '属性' 或 'Attribute' 的可见区域
                const results = [];
                document.querySelectorAll('.ant-form-item, .ant-card, .ant-collapse').forEach(el => {
                    const text = (el.innerText || '').substring(0, 300);
                    if (text.includes('属性') || text.includes('Attribute') || text.includes('规格')) {
                        const cls = typeof el.className === 'string' ? el.className : '';
                        const rect = el.getBoundingClientRect();
                        results.push({
                            tag: el.tagName,
                            class: cls.substring(0, 150),
                            visible: rect.width > 0 && rect.height > 0,
                            text: text,
                        });
                    }
                });
                return JSON.stringify(results, null, 2);
            }
        """))

    # 查找所有 ant-collapse 面板（可能有多个折叠面板）
    log("3b. 产品属性 — 所有折叠面板",
        page.evaluate("""
            () => {
                const results = [];
                document.querySelectorAll('.ant-collapse-item, .ant-collapse-header').forEach((el, i) => {
                    const rect = el.getBoundingClientRect();
                    const cls = typeof el.className === 'string' ? el.className : '';
                    results.push({
                        index: i,
                        tag: el.tagName,
                        class: cls.substring(0, 150),
                        text: (el.innerText || '').substring(0, 200),
                        visible: rect.width > 0,
                    });
                });
                return JSON.stringify(results, null, 2);
            }
        """))

    # ============================================================
    # 4. 探索 价格
    # ============================================================
    log("4. 价格 — name='price' input 周围结构",
        page.evaluate("""
            () => {
                const input = document.querySelector('input[name="price"]');
                if (!input) return 'NOT FOUND';
                const formItem = input.closest('.ant-form-item');
                const results = {
                    input_html: input.outerHTML,
                    input_value: input.value,
                    input_placeholder: input.placeholder,
                    formItem_class: formItem ? (typeof formItem.className === 'string' ? formItem.className : '') : 'N/A',
                    formItem_text: formItem ? (formItem.innerText || '').substring(0, 300) : 'N/A',
                };
                // 同时找所有含 "price" class 或 name 的 input
                const allPriceInputs = [];
                document.querySelectorAll('input').forEach(el => {
                    const name = (el.name || '').toLowerCase();
                    const cls = (typeof el.className === 'string' ? el.className : '').toLowerCase();
                    if (name.includes('price') || cls.includes('price')) {
                        allPriceInputs.push({
                            name: el.name,
                            placeholder: el.placeholder,
                            id: el.id,
                        });
                    }
                });
                results.all_price_inputs = allPriceInputs;
                return JSON.stringify(results, null, 2);
            }
        """))

    log("4b. 价格 — 占位符含 '价格' 或 'price' 的 input",
        page.evaluate("""
            () => {
                const results = [];
                document.querySelectorAll('input').forEach(el => {
                    const ph = (el.placeholder || '').toLowerCase();
                    if (ph.includes('价格') || ph.includes('price') || ph.includes('金额')) {
                        const rect = el.getBoundingClientRect();
                        if (rect.width > 0) {
                            results.push({
                                placeholder: el.placeholder,
                                name: el.name,
                                id: el.id,
                                value: el.value,
                                type: el.type,
                            });
                        }
                    }
                });
                return JSON.stringify(results, null, 2);
            }
        """))

    # ============================================================
    # 5. 探索 物品状况
    # ============================================================
    log("5. 物品状况 — label 含 '状况' 或 'condition' 的元素",
        page.evaluate("""
            () => {
                const results = [];
                document.querySelectorAll('.ant-form-item').forEach(el => {
                    const text = (el.innerText || '').substring(0, 200);
                    if (text.includes('状况') || text.includes('Condition') || text.includes('condition')) {
                        const cls = typeof el.className === 'string' ? el.className : '';
                        const rect = el.getBoundingClientRect();
                        // 找内部 select
                        const select = el.querySelector('.ant-select');
                        const inputs = el.querySelectorAll('input');
                        results.push({
                            class: cls.substring(0, 150),
                            visible: rect.width > 0,
                            text: text,
                            hasSelect: !!select,
                            inputs: Array.from(inputs).map(i => ({name: i.name, placeholder: i.placeholder, type: i.type})),
                        });
                    }
                });
                return JSON.stringify(results, null, 2);
            }
        """))

    # 也找 radio group（有些状况可能是 radio 而不是 select）
    log("5b. 物品状况 — 所有 radio group",
        page.evaluate("""
            () => {
                const results = [];
                document.querySelectorAll('.ant-radio-group, .ant-radio-wrapper, [name*="condition"], [name*="status"]').forEach(el => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width > 0) {
                        const cls = typeof el.className === 'string' ? el.className : '';
                        results.push({
                            tag: el.tagName,
                            class: cls.substring(0, 150),
                            name: el.name || el.getAttribute('name') || '',
                            text: (el.innerText || '').substring(0, 150),
                        });
                    }
                });
                return JSON.stringify(results, null, 2);
            }
        """))

    # ============================================================
    # 6. 完整表单摘要 — 所有 ant-form-item label
    # ============================================================
    log("6. 全表单摘要 — 所有有 label 的 ant-form-item",
        page.evaluate("""
            () => {
                const results = [];
                document.querySelectorAll('.ant-form-item').forEach((el, i) => {
                    const label = el.querySelector('.ant-form-item-label label');
                    const rect = el.getBoundingClientRect();
                    if (rect.width > 0 && label) {
                        const inputs = el.querySelectorAll('input:not([type="hidden"]), .ant-select, textarea');
                        results.push({
                            index: i,
                            label: (label.innerText || '').trim().substring(0, 60),
                            hasSelect: el.querySelector('.ant-select') ? true : false,
                            hasInput: el.querySelector('input:not([type="hidden"])') ? true : false,
                            hasTextarea: el.querySelector('textarea') ? true : false,
                            inputs: Array.from(inputs).slice(0, 3).map(ip => ({
                                tag: ip.tagName,
                                placeholder: ip.placeholder || '',
                                name: ip.name || '',
                                id: ip.id || '',
                            })),
                        });
                    }
                });
                return JSON.stringify(results, null, 2);
            }
        """))

    print("\n\n浏览器保持打开。完成后关闭窗口。")
    try:
        page.wait_for_event("close", timeout=120000)
    except:
        pass
    context.close()

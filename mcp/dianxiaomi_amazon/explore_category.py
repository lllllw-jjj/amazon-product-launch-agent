"""探索 产品分类 category-list 组件 v5"""
import os, time, json
from playwright.sync_api import sync_playwright

USER_DATA_DIR = os.path.join(os.path.dirname(__file__), ".browser-data")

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

    # 用 page.locator + JS 结合探索 category-list 的父容器
    print("\n=== 在页面上找所有包含'分类'的可见文字 ===")
    # 用 locator 找所有可见元素，然后用 JS 过滤
    texts = page.evaluate("""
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
                // Only look at leaf text nodes
                if (node.children.length === 0 && node.innerText && node.innerText.includes('分类')) {
                    const text = node.innerText.trim();
                    if (text.length > 0 && text.length < 100) {
                        const cls = typeof node.className === 'string' ? node.className : '';
                        const rect = node.getBoundingClientRect();
                        if (rect.width > 0 && rect.height > 0) {
                            results.push({
                                tag: node.tagName,
                                class: cls.substring(0, 120),
                                text: text.substring(0, 80),
                                id: node.id || '',
                                html: node.outerHTML.substring(0, 500),
                            });
                        }
                    }
                }
            }
            return results;
        }
    """)
    for t in texts[:15]:
        print(f"  [{t['tag']}] class={t['class'][:80]}")
        print(f"       text={t['text'][:60]}")
        print(f"       html={t['html'][:200]}")

    # 核心：探索 category-list 的整个 ant-form-item
    print("\n=== category-list ant-form-item 全 HTML ===")
    html = page.evaluate("""
        () => {
            const el = document.querySelector('.category-list');
            if (!el) return 'NOT FOUND';
            const formItem = el.closest('.ant-form-item');
            if (!formItem) return 'FORM ITEM NOT FOUND';
            return formItem.innerHTML.substring(0, 5000);
        }
    """)
    print(html[:4000])

    # 尝试直接点击 category-list 本身
    print("\n=== 尝试点击 category-list ===")
    cat = page.locator('.category-list, [class*="category-list"]').first
    if cat.count() > 0:
        try:
            cat.click(force=True)
            print("已 force-click category-list")
            time.sleep(2)
        except Exception as e:
            print(f"点击失败: {e}")

    # 检查是否有新出现的弹窗
    print("\n=== 当前页面所有 class 含 modal/drawer/dialog/tree/cascader 的可见元素 ===")
    visible = page.evaluate("""
        () => {
            const results = [];
            const keywords = ['modal', 'drawer', 'dialog', 'tree', 'cascader', 'picker-panel', 'category'];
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
                            class: cls.substring(0, 200),
                            text: (el.innerText || '').substring(0, 300),
                        });
                    }
                });
            });
            return results;
        }
    """)
    for v in visible:
        print(f"  [{v['kw']}] {v['tag']} | {v['class'][:120]}")
        print(f"    text: {v['text'][:200]}")

    print("\n浏览器保持打开。完成后关闭窗口。")
    try:
        page.wait_for_event("close", timeout=120000)
    except:
        pass
    context.close()

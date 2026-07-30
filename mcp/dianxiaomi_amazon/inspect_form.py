"""抓取 店小秘 Amazon 刊登页面完整表单结构"""
import json, os, sys, time
from playwright.sync_api import sync_playwright

USER_DATA_DIR = os.path.join(os.path.dirname(__file__), ".browser-data")
OUTPUT = os.path.join(os.path.dirname(__file__), "form_structure.txt")
os.makedirs(USER_DATA_DIR, exist_ok=True)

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

    if "login" in page.url.lower() or "passport" in page.url.lower():
        print("等待登录...")
        page.wait_for_url("**/web/amazon/**", timeout=300000)
        page.goto("https://www.dianxiaomi.com/web/amazon/add", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_load_state("networkidle", timeout=30000)

    time.sleep(8)

    lines = []
    lines.append(f"URL: {page.url}\n")

    # JS 注入：爬取所有 input/textarea/select 及其相邻 label 的完整信息
    form_data = page.evaluate("""
    () => {
        const results = [];
        // 找所有带 label 的表单项容器
        const containers = document.querySelectorAll('.el-form-item, .form-item, .ant-form-item, .dxm-form-item, [class*="form-item"], [class*="FormItem"]');

        // 如果没有容器，直接找 label
        const labels = document.querySelectorAll('label');

        labels.forEach(label => {
            const text = (label.innerText || '').trim();
            if (!text || text.length > 60) return;

            // 找 label 后面最近的 input/textarea/select
            let input = null;
            let elType = '';

            // 先在同级或父级内找
            const parent = label.closest('div') || label.parentElement;
            if (parent) {
                input = parent.querySelector('input:not([type="hidden"]):not([type="radio"]):not([type="checkbox"])');
                if (!input) input = parent.querySelector('textarea');
                if (!input) input = parent.querySelector('select');
                if (!input) input = parent.querySelector('.el-select, .ant-select, [class*="select"]');
                if (!input) input = parent.querySelector('input[type="radio"]');
                if (!input) input = parent.querySelector('input[type="checkbox"]');
            }

            // 没找到就在整个页面搜相邻的
            if (!input) {
                const next = label.nextElementSibling;
                if (next) {
                    input = next.querySelector('input:not([type="hidden"]), textarea, select');
                    if (!input && (next.tagName === 'INPUT' || next.tagName === 'TEXTAREA' || next.tagName === 'SELECT')) {
                        input = next;
                    }
                }
            }

            if (input) {
                elType = input.tagName.toLowerCase();
                if (elType === 'div' || elType === 'span') elType = 'custom-select';
            }

            results.push({
                label: text,
                elType: elType || 'unknown',
                placeholder: input ? (input.getAttribute('placeholder') || '') : '',
                name: input ? (input.getAttribute('name') || '') : '',
                type: input ? (input.getAttribute('type') || '') : '',
                className: input ? (input.className || '').substring(0, 80) : '',
                id: input ? (input.getAttribute('id') || '') : '',
            });
        });

        return results;
    }
    """)

    lines.append(f"=== FORM FIELDS ({len(form_data)}) ===\n")
    for item in form_data:
        lines.append(
            f"  label='{item['label']}' | type={item['type']} | elType={item['elType']} | "
            f"placeholder='{item['placeholder'][:80]}' | name='{item['name']}' | id='{item['id'][:30]}' | "
            f"class='{item['className'][:60]}'"
        )

    # Also get standalone inputs without labels
    standalone = page.evaluate("""
    () => {
        const inputs = document.querySelectorAll('input[type="text"]:not([style*="display: none"]):not([style*="display:none"]), textarea:not([style*="display: none"]):not([style*="display:none"])');
        const results = [];
        inputs.forEach(el => {
            const rect = el.getBoundingClientRect();
            if (rect.width > 0 && rect.height > 0) {
                results.push({
                    tag: el.tagName,
                    placeholder: el.getAttribute('placeholder') || '',
                    name: el.getAttribute('name') || '',
                    id: el.getAttribute('id') || '',
                    className: (el.className || '').substring(0, 60),
                });
            }
        });
        return results;
    }
    """)

    lines.append(f"\n=== ALL VISIBLE INPUTS/TEXTAREAS ({len(standalone)}) ===\n")
    for item in standalone:
        lines.append(
            f"  tag={item['tag']} | placeholder='{item['placeholder'][:100]}' | "
            f"name='{item['name']}' | id='{item['id'][:30]}' | class='{item['className'][:60]}'"
        )

    result = "\n".join(lines)
    with open(OUTPUT, "w", encoding="utf-8") as f:
        f.write(result)

    print(f"Done! Output written to {OUTPUT}")
    print(result[:3000])
    context.close()

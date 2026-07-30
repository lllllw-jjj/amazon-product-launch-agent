"""
Amazon Listing Creator — 店小秘版

保留原项目的 Web UI + Playwright 自动填表能力。
Listing 内容由 Codex 生成，项目本身不再调用 MiniMax/OpenAI 生成 Listing。
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from listing_utils import listing_template, normalize_attributes, validate_attributes

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", os.urandom(24).hex())

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, ".filler_state.json")
SIGNAL_FILE = os.path.join(BASE_DIR, ".filler_signal.txt")
PID_FILE = os.path.join(BASE_DIR, ".filler_pid.txt")


@app.route("/")
def index():
    return render_template("index.html", template=listing_template())


@app.route("/api/template")
def template():
    """返回 Codex 应生成的 Listing JSON 模板。"""
    return jsonify({"ok": True, **listing_template()})


@app.route("/api/validate", methods=["POST"])
def validate_listing():
    """校验并标准化 Codex 生成的 Listing JSON。"""
    data = request.get_json(force=True) or {}
    raw = data.get("attributes", data.get("json", data.get("input", {})))

    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError as exc:
            return jsonify({"ok": False, "errors": [f"JSON 解析失败: {exc}"], "warnings": []}), 400

    result = validate_attributes(raw)
    status = 200 if result.get("ok") else 400
    return jsonify(result), status


@app.route("/api/generate", methods=["POST"])
def generate_compatibility():
    """
    兼容旧前端/旧脚本的路由名。

    现在不再调用 MiniMax/OpenAI 生成 Listing。
    请把 Codex 生成好的 JSON 传入 input/json/attributes，本接口只负责解析、校验和标准化。
    """
    data = request.get_json(force=True) or {}
    raw = data.get("attributes", data.get("json", data.get("input", {})))

    if isinstance(raw, str):
        raw = raw.strip()
        if not raw:
            return jsonify({
                "ok": False,
                "error": "请粘贴 Codex 生成的 Listing JSON。本项目不再调用大模型生成 Listing。",
            }), 400
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return jsonify({
                "ok": False,
                "error": "当前 /api/generate 只接受 Codex 生成好的 JSON，不再接受自然语言商品描述。",
            }), 400

    result = validate_attributes(raw)
    if not result.get("ok"):
        return jsonify({"ok": False, **result}), 400
    return jsonify({"ok": True, "attributes": result["attributes"], "warnings": result.get("warnings", [])})


@app.route("/api/fill", methods=["POST"])
def fill_form():
    """启动 Playwright 填入店小秘表单。"""
    data = request.get_json(force=True) or {}
    attributes = data.get("attributes", {})

    if not attributes:
        return jsonify({"ok": False, "error": "没有可填入的数据"}), 400

    validation = validate_attributes(attributes)
    if not validation.get("ok"):
        return jsonify({
            "ok": False,
            "error": "Listing JSON 校验失败",
            "errors": validation.get("errors", []),
            "warnings": validation.get("warnings", []),
            "attributes": validation.get("attributes", {}),
        }), 400

    script_path = os.path.join(BASE_DIR, "filler.py")
    payload = json.dumps(normalize_attributes(attributes), ensure_ascii=False)

    # 清除旧状态文件
    for path in [STATE_FILE, SIGNAL_FILE]:
        if os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass

    # 杀死旧的 filler 进程，避免浏览器锁冲突
    if os.path.exists(PID_FILE):
        try:
            old_pid = int(open(PID_FILE, "r", encoding="utf-8").read().strip())
            os.kill(old_pid, signal.SIGKILL)
        except Exception:
            pass

    try:
        proc = subprocess.Popen(
            [sys.executable, script_path, payload, "--web-mode"],
            cwd=BASE_DIR,
            stdin=subprocess.DEVNULL,
        )
        with open(PID_FILE, "w", encoding="utf-8") as f:
            f.write(str(proc.pid))
        return jsonify({
            "ok": True,
            "message": "Playwright 已启动",
            "pid": proc.pid,
            "warnings": validation.get("warnings", []),
            "attributes": validation.get("attributes", {}),
        })
    except Exception as exc:  # noqa: BLE001
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/fill/status")
def fill_status():
    """查询 filler 当前状态。"""
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                state = json.load(f)
            return jsonify({"ok": True, **state})
        except Exception:
            pass
    return jsonify({"ok": True, "paused": False, "done": False, "message": "等待启动..."})


@app.route("/api/fill/continue", methods=["POST"])
def fill_continue():
    """发送继续信号给 filler。"""
    data = request.get_json(force=True) or {}
    step = data.get("step", "category")
    if step not in {"category", "product_id"}:
        return jsonify({"ok": False, "error": "step 只能是 category 或 product_id"}), 400
    try:
        with open(SIGNAL_FILE, "w", encoding="utf-8") as f:
            f.write(step)
        return jsonify({"ok": True, "signal": step})
    except Exception as exc:  # noqa: BLE001
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/fill/stop", methods=["POST"])
def fill_stop():
    """停止当前 filler 进程。"""
    if os.path.exists(PID_FILE):
        try:
            old_pid = int(open(PID_FILE, "r", encoding="utf-8").read().strip())
            os.kill(old_pid, signal.SIGKILL)
        except Exception:
            pass
    for path in [PID_FILE, STATE_FILE, SIGNAL_FILE]:
        if os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass
    return jsonify({"ok": True, "message": "已停止并清理状态文件"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port, debug=True)

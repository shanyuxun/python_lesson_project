"""Local HTML interface for the campus expense tracker."""
from __future__ import annotations

import json
import os
import threading
import webbrowser
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from analytics import (
    basic_statistics,
    category_statistics,
    current_month_spending,
    highest_spending_day,
    monthly_trend,
    valid_records,
    export_analysis_csv,
)
from query import filter_by_amount_range, filter_by_category, filter_by_date_range
from records import CATEGORIES, create_record
from storage import (
    DEFAULT_DATA_FILE,
    load_config,
    load_from_csv,
    load_from_json,
    save_config,
    save_to_csv,
    save_to_json,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RECORD_DIR = os.path.join(BASE_DIR, "records")
HTML_FILE = os.path.join(BASE_DIR, "index.html")
LOCK = threading.RLock()


def load_records(config: dict) -> list[dict]:
    filename = config.get("data_file", DEFAULT_DATA_FILE)
    if config.get("format") == "csv":
        return load_from_csv(filename)
    return load_from_json(filename)


CONFIG = load_config(os.path.join(BASE_DIR, "expense_config.json"))
if not os.path.isabs(CONFIG.get("data_file", "")):
    CONFIG["data_file"] = os.path.join(BASE_DIR, CONFIG.get("data_file", DEFAULT_DATA_FILE))
RECORDS = load_records(CONFIG)


def save_records() -> None:
    os.makedirs(RECORD_DIR, exist_ok=True)
    filename = CONFIG.get("data_file") or DEFAULT_DATA_FILE
    if CONFIG.get("format") == "csv":
        save_to_csv(RECORDS, filename)
    else:
        save_to_json(RECORDS, filename)
    save_config(CONFIG, os.path.join(BASE_DIR, "expense_config.json"))


def make_state(records: list[dict] | None = None) -> dict:
    rows = records if records is not None else RECORDS
    clean = valid_records(rows)
    total, average, maximum = basic_statistics(clean)
    month_spent = current_month_spending(clean)
    budget = CONFIG.get("budget")
    daily_peak = highest_spending_day(clean)
    return {
        "records": sorted(clean, key=lambda row: (row["date"], row["amount"]), reverse=True),
        "categories": list(CATEGORIES),
        "budget": budget,
        "format": CONFIG.get("format", "json"),
        "stats": {
            "count": len(clean),
            "total": total,
            "average": average,
            "maximum": maximum,
            "month_spent": month_spent,
            "month_budget": budget,
            "daily_peak": {"date": daily_peak[0], "amount": daily_peak[1]} if daily_peak else None,
            "category": category_statistics(clean),
            "trend": monthly_trend(clean),
        },
    }


class ExpenseHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        print("[web] " + (format % args))

    def send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length > 1_000_000:
            raise ValueError("提交内容过大。")
        raw = self.rfile.read(length) if length else b"{}"
        value = json.loads(raw.decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError("请求格式无效。")
        return value

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/state":
            with LOCK:
                self.send_json(200, make_state())
            return
        if path in {"/", "/index.html"}:
            try:
                with open(HTML_FILE, "rb") as file:
                    body = file.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
                self.end_headers()
                self.wfile.write(body)
            except OSError as exc:
                self.send_json(500, {"error": str(exc)})
            return
        static_files = {
            "/style.css": (os.path.join(BASE_DIR, "style.css"), "text/css; charset=utf-8"),
            "/app.js": (os.path.join(BASE_DIR, "app.js"), "application/javascript; charset=utf-8"),
        }
        if path in static_files:
            filename, content_type = static_files[path]
            try:
                with open(filename, "rb") as file:
                    body = file.read()
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                self.wfile.write(body)
            except OSError as exc:
                self.send_json(404, {"error": str(exc)})
            return
        self.send_json(404, {"error": "找不到此页面。"})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            data = self.read_json()
            with LOCK:
                if path == "/api/record":
                    row = create_record(
                        data.get("date", date.today().isoformat()),
                        data.get("category", ""),
                        str(data.get("amount", "")),
                        data.get("note", ""),
                    )
                    RECORDS.append(row)
                    save_records()
                    self.send_json(200, {"ok": True, "state": make_state()})
                    return
                if path == "/api/delete":
                    target = data.get("record")
                    if not isinstance(target, dict):
                        raise ValueError("找不到这条消费记录。")
                    target = create_record(target.get("date", ""), target.get("category", ""), str(target.get("amount", "")), target.get("note", ""))
                    for pos, row in enumerate(RECORDS):
                        if row == target:
                            RECORDS.pop(pos)
                            break
                    else:
                        raise ValueError("这条消费记录已不存在，请刷新后重试。")
                    save_records()
                    self.send_json(200, {"ok": True, "state": make_state()})
                    return
                if path == "/api/budget":
                    value = data.get("budget")
                    if value in (None, ""):
                        CONFIG["budget"] = None
                    else:
                        value = float(value)
                        if value < 0 or value != value or value == float("inf"):
                            raise ValueError("预算请输入不小于 0 的有效金额。")
                        CONFIG["budget"] = round(value, 2)
                    save_config(CONFIG, os.path.join(BASE_DIR, "expense_config.json"))
                    self.send_json(200, {"ok": True, "state": make_state()})
                    return
                if path == "/api/filter":
                    subset = list(RECORDS)
                    category = data.get("category", "全部类别")
                    if category != "全部类别":
                        subset = filter_by_category(subset, category)
                    start, end = data.get("start", ""), data.get("end", "")
                    if start or end:
                        subset = filter_by_date_range(subset, start or "0001-01-01", end or "9999-12-31")
                    minimum, maximum = data.get("minimum", ""), data.get("maximum", "")
                    if minimum != "" or maximum != "":
                        subset = filter_by_amount_range(subset, float(minimum or 0), float(maximum or 1e100))
                    self.send_json(200, {"ok": True, "records": make_state(subset)["records"]})
                    return
                if path == "/api/persistence":
                    operation = data.get("operation")
                    fmt = data.get("format", "json")
                    if fmt not in {"json", "csv"}:
                        raise ValueError("请选择 JSON 或 CSV 格式。")
                    filename = os.path.join(RECORD_DIR, "expenses." + fmt)
                    if operation == "save":
                        if fmt == "json":
                            save_to_json(RECORDS, filename)
                        else:
                            save_to_csv(RECORDS, filename)
                    elif operation == "load":
                        loaded = load_from_json(filename) if fmt == "json" else load_from_csv(filename)
                        RECORDS[:] = loaded
                    else:
                        raise ValueError("未知的数据操作。")
                    CONFIG.update(format=fmt, data_file=filename)
                    save_records()
                    self.send_json(200, {"ok": True, "message": "数据" + ("已保存" if operation == "save" else "已载入"), "state": make_state()})
                    return
                if path == "/api/export":
                    name = "校园消费分析报表_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".csv"
                    filename = os.path.join(RECORD_DIR, name)
                    result = export_analysis_csv(RECORDS, filename)
                    if not result:
                        raise ValueError("暂无有效记录，无法导出报表。")
                    self.send_json(200, {"ok": True, "filename": name, "path": filename})
                    return
            self.send_json(404, {"error": "找不到此操作。"})
        except (ValueError, TypeError, json.JSONDecodeError, OSError) as exc:
            self.send_json(400, {"error": str(exc)})


def run_server(host: str = "127.0.0.1", port: int = 8765) -> None:
    url = f"http://127.0.0.1:{port}"
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), ExpenseHandler)
    except OSError as exc:
        print(f"无法启动工作台：端口 {port} 正被占用。请先关闭旧服务窗口再运行。")
        print(f"详细信息：{exc}")
        return
    print("校园消费记账工作台已启动：" + url)
    print("按 Ctrl+C 停止服务。")
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    try:
        worker.start()
        threading.Event().wait(0.6)
        try:
            if hasattr(os, "startfile"):
                os.startfile(url)
            else:
                webbrowser.open(url, new=2)
        except OSError as exc:
            print("无法自动打开浏览器，请手动访问：" + url + "（" + str(exc) + "）")
        worker.join()
    except KeyboardInterrupt:
        print("\n工作台服务已停止。")
    finally:
        server.shutdown()
        server.server_close()




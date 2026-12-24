"""CSV/JSON persistence for expense records and application settings."""

import csv
import json
import math
import os

from records import create_record


FIELDS = ("date", "category", "amount", "note")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "expense_config.json")
DEFAULT_DATA_FILE = "expenses.json"


def resolve_filename(filename: str) -> str:
    """Resolve project-relative filenames and recover moved project paths."""
    if not isinstance(filename, str) or not filename.strip():
        return os.path.join(BASE_DIR, DEFAULT_DATA_FILE)

    filename = filename.strip()
    if os.path.isabs(filename):
        if os.path.isfile(filename):
            return filename
        try:
            if os.path.commonpath((BASE_DIR, filename)) == BASE_DIR:
                return filename
        except ValueError:
            pass
        candidates = [
            os.path.join(BASE_DIR, "records", os.path.basename(filename)),
            os.path.join(BASE_DIR, os.path.basename(filename)),
        ]
        for candidate in candidates:
            if os.path.isfile(candidate):
                return candidate
        return filename
    else:
        candidates = [os.path.join(BASE_DIR, filename)]
        # A relative name may refer to a file in records/ even if the
        # configuration predates the portable path format.
        if os.path.dirname(filename) == "":
            candidates.append(os.path.join(BASE_DIR, "records", filename))

    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
    return candidates[0]


def _portable_config(config: dict) -> dict:
    portable = dict(config)
    data_file = portable.get("data_file")
    if isinstance(data_file, str):
        resolved = resolve_filename(data_file)
        try:
            portable["data_file"] = os.path.relpath(resolved, BASE_DIR)
        except ValueError:
            portable["data_file"] = resolved
    return portable


def _normalize_record(raw_record: dict, row_number: int) -> dict | None:
    try:
        return create_record(
            str(raw_record.get("date", "")).strip(),
            str(raw_record.get("category", "")).strip(),
            str(raw_record.get("amount", "")).strip(),
            str(raw_record.get("note", "") or "").strip(),
        )
    except (ValueError, AttributeError) as exc:
        print(f"跳过第 {row_number} 条无效记录：{exc}")
        return None


def save_to_csv(records: list[dict], filename: str = "expenses.csv") -> None:
    filename = resolve_filename(filename)
    os.makedirs(os.path.dirname(filename) or BASE_DIR, exist_ok=True)
    with open(filename, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        for record in records:
            writer.writerow({field: record.get(field, "") for field in FIELDS})
    print(f"已保存 {len(records)} 条记录到 {filename}")


def load_from_csv(filename: str = "expenses.csv") -> list[dict]:
    filename = resolve_filename(filename)
    try:
        with open(filename, "r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            if not reader.fieldnames or not {"date", "category", "amount"}.issubset(reader.fieldnames):
                print("CSV 缺少必需字段（date、category、amount），未加载记录。")
                return []
            result = []
            for row_number, row in enumerate(reader, start=2):
                normalized = _normalize_record(row, row_number)
                if normalized is not None:
                    result.append(normalized)
            if not result:
                print("CSV 文件为空或没有有效记录。")
            return result
    except FileNotFoundError:
        print(f"文件不存在：{filename}")
    except (OSError, csv.Error) as exc:
        print(f"读取 CSV 失败：{exc}")
    return []


def save_to_json(records: list[dict], filename: str = DEFAULT_DATA_FILE) -> None:
    filename = resolve_filename(filename)
    os.makedirs(os.path.dirname(filename) or BASE_DIR, exist_ok=True)
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(records, file, ensure_ascii=False, indent=2)
    print(f"已保存 {len(records)} 条记录到 {filename}")


def load_from_json(filename: str = DEFAULT_DATA_FILE) -> list[dict]:
    filename = resolve_filename(filename)
    try:
        with open(filename, "r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, list):
            print("JSON 数据格式错误：顶层数据应为列表。")
            return []
        result = []
        for row_number, item in enumerate(data, start=1):
            if not isinstance(item, dict):
                print(f"跳过第 {row_number} 条无效记录：记录应为对象。")
                continue
            normalized = _normalize_record(item, row_number)
            if normalized is not None:
                result.append(normalized)
        if not result:
            print("JSON 文件为空或没有有效记录。")
        return result
    except FileNotFoundError:
        print(f"文件不存在：{filename}")
    except json.JSONDecodeError as exc:
        print(f"JSON 格式损坏：{exc}")
    except OSError as exc:
        print(f"读取 JSON 失败：{exc}")
    return []


def save_config(config: dict, filename: str = CONFIG_FILE) -> None:
    filename = resolve_filename(filename)
    os.makedirs(os.path.dirname(filename) or BASE_DIR, exist_ok=True)
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(_portable_config(config), file, ensure_ascii=False, indent=2)


def load_config(filename: str = CONFIG_FILE) -> dict:
    filename = resolve_filename(filename)
    defaults = {"format": "json", "data_file": DEFAULT_DATA_FILE, "budget": None}
    try:
        with open(filename, "r", encoding="utf-8") as file:
            config = json.load(file)
        if not isinstance(config, dict):
            print("配置文件格式错误，使用默认配置。")
            return defaults
        data_format = config.get("format")
        data_file = config.get("data_file")
        if data_format not in {"csv", "json"} or not isinstance(data_file, str) or not data_file.strip():
            print("配置项无效，使用默认配置。")
            return defaults
        budget = config.get("budget")
        if (
            budget is not None
            and (
                isinstance(budget, bool)
                or not isinstance(budget, (int, float))
                or not math.isfinite(budget)
                or budget < 0
            )
        ):
            print("预算配置无效，暂不启用预算提醒。")
            budget = None
        resolved_data_file = resolve_filename(data_file)
        return {"format": data_format, "data_file": resolved_data_file, "budget": budget}
    except FileNotFoundError:
        return defaults
    except (OSError, json.JSONDecodeError) as exc:
        print(f"读取配置失败，使用默认配置：{exc}")
        return defaults

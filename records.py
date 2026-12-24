"""Expense record creation and validation."""

from datetime import date, datetime
import math


CATEGORIES = ("餐饮", "交通", "购物", "学习", "娱乐", "医疗", "教育", "转账", "其他")


def validate_date(value: str) -> str:
    value = value.strip()
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError("日期格式应为 YYYY-MM-DD，例如 2026-12-09。") from exc
    if parsed.isoformat() != value:
        raise ValueError("日期格式应为 YYYY-MM-DD，例如 2026-12-09。")
    return value


def validate_amount(value: str) -> float:
    try:
        amount = float(value)
    except ValueError as exc:
        raise ValueError("金额必须是数字。") from exc
    if not math.isfinite(amount) or amount <= 0:
        raise ValueError("金额必须是大于 0 的有效数字。")
    return round(amount, 2)


def create_record(record_date: str, category: str, amount: str, note: str = "") -> dict:
    normalized_date = validate_date(record_date)
    if category not in CATEGORIES:
        raise ValueError("消费类别无效。")
    normalized_amount = validate_amount(amount)
    return {
        "date": normalized_date,
        "category": category,
        "amount": normalized_amount,
        "note": note.strip(),
    }


def _prompt_record() -> dict:
    while True:
        record_date = input("消费日期（YYYY-MM-DD，直接回车使用今天）：").strip()
        if not record_date:
            record_date = date.today().isoformat()
        try:
            record_date = validate_date(record_date)
            break
        except ValueError as exc:
            print(exc)

    print("消费类别：")
    for index, category in enumerate(CATEGORIES, start=1):
        print(f"{index}. {category}")
    while True:
        try:
            category_number = int(input("请选择类别编号：").strip())
            if 1 <= category_number <= len(CATEGORIES):
                category = CATEGORIES[category_number - 1]
                break
            print("类别编号超出范围，请重新输入。")
        except ValueError:
            print("请输入数字类别编号。")

    while True:
        try:
            amount = validate_amount(input("消费金额：").strip())
            break
        except ValueError as exc:
            print(exc)

    note = input("备注（可留空）：")
    return create_record(record_date, category, str(amount), note)


def add_records(records: list[dict], ask_yes_no) -> None:
    """Prompt for one or more records and append them to the shared list."""
    while True:
        record = _prompt_record()
        records.append(record)
        print("记录已添加。")
        if not ask_yes_no("是否继续录入？(y/n)："):
            break

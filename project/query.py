"""Viewing and filtering expense records."""

from datetime import datetime
import math

from records import validate_date


def show_records(records: list[dict]) -> None:
    if not records:
        print("暂无消费记录。")
        return
    print(f"\n共 {len(records)} 条消费记录：")
    print(f"{'日期':<12} {'类别':<8} {'金额':>10} 备注")
    print("-" * 48)
    for record in sorted(records, key=lambda item: item["date"]):
        print(
            f"{record['date']:<12} {record['category']:<8} "
            f"{record['amount']:>10.2f} {record.get('note', '')}"
        )


def filter_by_category(records: list[dict], category: str) -> list[dict]:
    return [record for record in records if record.get("category") == category]


def filter_by_date_range(records: list[dict], start_date: str, end_date: str) -> list[dict]:
    start = datetime.strptime(validate_date(start_date), "%Y-%m-%d").date()
    end = datetime.strptime(validate_date(end_date), "%Y-%m-%d").date()
    if start > end:
        raise ValueError("开始日期不能晚于结束日期。")
    return [
        record for record in records
        if start <= datetime.strptime(validate_date(record["date"]), "%Y-%m-%d").date() <= end
    ]


def filter_by_amount_range(records: list[dict], minimum: float, maximum: float) -> list[dict]:
    if (
        not math.isfinite(minimum)
        or not math.isfinite(maximum)
        or minimum < 0
        or maximum < minimum
    ):
        raise ValueError("金额区间无效，请确保最小金额不小于 0 且不大于最大金额。")
    return [
        record for record in records
        if minimum <= float(record["amount"]) <= maximum
    ]


def count_by_category(records: list[dict], category: str) -> int:
    return len(filter_by_category(records, category))


def available_categories(records: list[dict]) -> set[str]:
    return {record["category"] for record in records if record.get("category")}

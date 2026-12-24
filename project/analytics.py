"""Expense totals and trend analysis."""

from collections import defaultdict
import csv
from datetime import date, datetime
import math

from records import CATEGORIES


def valid_records(records: list[dict]) -> list[dict]:
    """Return records with a valid ISO date, category, and positive finite amount."""
    cleaned = []
    for record in records:
        try:
            record_date = datetime.strptime(record["date"], "%Y-%m-%d").date()
            amount = float(record["amount"])
            category = str(record["category"]).strip()
            if (
                record_date.isoformat() != record["date"]
                or not math.isfinite(amount)
                or amount <= 0
                or category not in CATEGORIES
            ):
                continue
            cleaned.append({
                "date": record_date.isoformat(),
                "category": category,
                "amount": round(amount, 2),
                "note": str(record.get("note", "")).strip(),
            })
        except (KeyError, TypeError, ValueError):
            continue
    return cleaned


def basic_statistics(records: list[dict]) -> tuple[float, float, float]:
    amounts = [record["amount"] for record in valid_records(records)]
    if not amounts:
        return 0.0, 0.0, 0.0
    total = round(sum(amounts), 2)
    average = round(total / len(amounts), 2)
    maximum = round(max(amounts), 2)
    return total, average, maximum


def category_statistics(records: list[dict]) -> dict[str, dict[str, float | int]]:
    cleaned = valid_records(records)
    totals: dict[str, float] = defaultdict(float)
    counts: dict[str, int] = defaultdict(int)
    for record in cleaned:
        totals[record["category"]] += record["amount"]
        counts[record["category"]] += 1
    overall = sum(totals.values())
    return {
        category: {
            "total": round(total, 2),
            "count": counts[category],
            "percentage": round(total / overall * 100, 2) if overall else 0.0,
        }
        for category, total in sorted(totals.items())
    }


def highest_spending_day(records: list[dict]) -> tuple[str, float] | None:
    daily_totals: dict[str, float] = defaultdict(float)
    for record in valid_records(records):
        daily_totals[record["date"]] += record["amount"]
    if not daily_totals:
        return None
    day, total = max(daily_totals.items(), key=lambda item: item[1])
    return day, round(total, 2)


def monthly_trend(records: list[dict]) -> dict[str, float]:
    totals: dict[str, float] = defaultdict(float)
    for record in valid_records(records):
        record_date = date.fromisoformat(record["date"])
        month = record_date.strftime("%Y-%m")
        totals[month] += record["amount"]
    return {month: round(totals[month], 2) for month in sorted(totals)}


def current_month_spending(records: list[dict], today: date | None = None) -> float:
    current_date = today or date.today()
    total = sum(
        record["amount"]
        for record in valid_records(records)
        if (record_date := date.fromisoformat(record["date"])).year == current_date.year
        and record_date.month == current_date.month
    )
    return round(total, 2)


def check_monthly_budget(
    records: list[dict],
    budget: float | None,
    today: date | None = None,
) -> bool:
    if budget is None or budget <= 0:
        return False
    spent = current_month_spending(records, today)
    budget_exceeded = spent > budget
    if budget_exceeded:
        print(f"\n预算提醒：本月已消费 {spent:.2f} 元，超过预算 {budget:.2f} 元！")
    elif spent >= budget * 0.8:
        print(f"\n预算提醒：本月消费已达预算80%，已消费 {spent:.2f}/{budget:.2f} 元")
    return budget_exceeded


def export_analysis_csv(records: list[dict], filename: str = "analysis_report.csv") -> bool:
    cleaned = valid_records(records)
    if not cleaned:
        print("暂无有效记录，无法导出统计报表。")
        return False

    total, average, maximum = basic_statistics(cleaned)
    with open(filename, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(("统计类型", "项目", "金额/数值", "笔数", "占比(%)"))
        writer.writerow(("汇总", "总消费", f"{total:.2f}", len(cleaned), ""))
        writer.writerow(("汇总", "平均每笔消费", f"{average:.2f}", len(cleaned), ""))
        writer.writerow(("汇总", "单笔最高消费", f"{maximum:.2f}", len(cleaned), ""))

        daily_maximum = highest_spending_day(cleaned)
        if daily_maximum:
            writer.writerow(("汇总", f"消费最高日 {daily_maximum[0]}", f"{daily_maximum[1]:.2f}", "", ""))

        for category, values in category_statistics(cleaned).items():
            writer.writerow((
                "类别",
                category,
                f"{values['total']:.2f}",
                values["count"],
                f"{values['percentage']:.2f}",
            ))
        for month, amount in monthly_trend(cleaned).items():
            writer.writerow(("月度", month, f"{amount:.2f}", "", ""))

    print(f"统计报表已导出：{filename}")
    return True


def show_analysis(records: list[dict]) -> None:
    cleaned = valid_records(records)
    if not cleaned:
        print("暂无有效记录，无法进行统计。")
        return

    total, average, maximum = basic_statistics(cleaned)
    print(f"\n有效记录：{len(cleaned)} 条")
    print(f"总消费：{total:.2f} 元")
    print(f"平均每笔：{average:.2f} 元")
    print(f"单笔最高：{maximum:.2f} 元")

    daily_maximum = highest_spending_day(cleaned)
    if daily_maximum:
        print(f"消费最高的一天：{daily_maximum[0]}，共 {daily_maximum[1]:.2f} 元")

    categories = category_statistics(cleaned)
    print("\n类别统计：")
    for category, values in categories.items():
        print(
            f"  {category}：{values['total']:.2f} 元，"
            f"{values['percentage']:.2f}%，{values['count']} 笔"
        )

    print("\n月度消费趋势：")
    for month, amount in monthly_trend(cleaned).items():
        print(f"  {month}：{amount:.2f} 元")

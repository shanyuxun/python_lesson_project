"""Expense charts. Matplotlib is loaded only when a chart is requested."""
import os
from analytics import category_statistics, monthly_trend, valid_records
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PICTURES_DIR = os.path.join(BASE_DIR, "pictures")
os.makedirs(PICTURES_DIR, exist_ok=True)

def _get_pyplot():
    try:
        import matplotlib.pyplot as plt
        from matplotlib import font_manager
    except ImportError as exc:
        raise RuntimeError("数据可视化需要 matplotlib，请运行：python -m pip install matplotlib") from exc
    available_fonts = {font.name for font in font_manager.fontManager.ttflist}
    for font_name in ("Microsoft YaHei", "SimHei", "Noto Sans SC", "WenQuanYi Zen Hei"):
        if font_name in available_fonts:
            plt.rcParams["font.sans-serif"] = [font_name, "DejaVu Sans"]
            break
    plt.rcParams["axes.unicode_minus"] = False
    return plt


def _category_totals(records: list[dict]) -> dict[str, float]:
    return {
        category: values["total"]
        for category, values in category_statistics(records).items()
    }


def _pie_data(totals: dict[str, float]) -> dict[str, float]:
    if not totals:
        return {}
    grand_total = sum(totals.values())
    grouped = {category: amount for category, amount in totals.items() if amount / grand_total >= 0.05}
    small_total = sum(amount for category, amount in totals.items() if category not in grouped)
    if small_total:
        grouped["其他"] = grouped.get("其他", 0.0) + small_total
    return grouped


def plot_pie(records: list[dict], filename: str = "category_pie.png") -> bool:
    totals = _pie_data(_category_totals(valid_records(records)))
    if not totals:
        print("暂无有效记录，无法绘制饼图。")
        return False
    plt = _get_pyplot()
    figure, axis = plt.subplots()
    axis.pie(totals.values(), labels=totals.keys(), autopct="%1.1f%%", startangle=90)
    axis.set_title("消费类别占比")
    figure.tight_layout()
    full_path=os.path.join(PICTURES_DIR, filename)
    figure.savefig(full_path, dpi=150)
    plt.close(figure)
    print(f"饼图已保存：{full_path}")
    return True


def plot_bar(records: list[dict], filename: str = "category_bar.png") -> bool:
    totals = _category_totals(valid_records(records))
    if not totals:
        print("暂无有效记录，无法绘制柱状图。")
        return False
    plt = _get_pyplot()
    figure, axis = plt.subplots()
    axis.bar(list(totals.keys()), list(totals.values()), color="steelblue")
    axis.set_title("各类别消费总额")
    axis.set_xlabel("消费类别")
    axis.set_ylabel("金额（元）")
    figure.tight_layout()
    full_path=os.path.join(PICTURES_DIR, filename)
    figure.savefig(full_path, dpi=150)
    plt.close(figure)
    print(f"柱状图已保存：{full_path}")
    return True


def plot_line(records: list[dict], filename: str = "monthly_trend.png") -> bool:
    trend = monthly_trend(valid_records(records))
    if not trend:
        print("暂无有效记录，无法绘制折线图。")
        return False
    plt = _get_pyplot()
    months = list(trend.keys())
    amounts = list(trend.values())
    figure, axis = plt.subplots()
    axis.plot(months, amounts, marker="o", color="darkorange")
    axis.set_title("月度消费趋势")
    axis.set_xlabel("月份")
    axis.set_ylabel("金额（元）")
    axis.tick_params(axis="x", rotation=30)
    figure.tight_layout()
    full_path=os.path.join(PICTURES_DIR, filename)
    figure.savefig(full_path, dpi=150)
    plt.close(figure)
    print(f"折线图已保存：{full_path}")
    return True

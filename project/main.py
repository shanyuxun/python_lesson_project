"""Assemble the six expense-tracker modules into a runnable application."""
import os
import math
import sys
from datetime import datetime
from analytics import check_monthly_budget, export_analysis_csv, show_analysis
from interaction import ask_yes_no, get_menu_choice, show_main_menu
from query import (
    count_by_category,
    filter_by_amount_range,
    filter_by_category,
    filter_by_date_range,
    show_records,
)
from records import CATEGORIES, add_records
from storage import (
    DEFAULT_DATA_FILE,
    load_config,
    load_from_csv,
    load_from_json,
    save_config,
    save_to_csv,
    save_to_json,
)
from visualization import plot_bar, plot_line, plot_pie

REDORD_DIR=os.path.join(os.path.dirname(__file__), "records")
os.makedirs(REDORD_DIR, exist_ok=True)
def query_menu(records: list[dict]) -> None:
    print("\n--- 记录筛选 ---")
    print("1. 按类别筛选")
    print("2. 按日期范围筛选")
    print("3. 按金额区间筛选")
    print("4. 统计某类别记录条数")
    choice = get_menu_choice("请选择：", {1, 2, 3, 4})
    try:
        if choice in {1, 4}:
            for index, category in enumerate(CATEGORIES, start=1):
                print(f"{index}. {category}")
            category_number = get_menu_choice("类别编号：", set(range(1, len(CATEGORIES) + 1)))
            category = CATEGORIES[category_number - 1]
            if choice == 1:
                show_records(filter_by_category(records, category))
            else:
                print(f"{category}记录共 {count_by_category(records, category)} 条。")
        elif choice == 2:
            start = input("开始日期（YYYY-MM-DD）：").strip()
            end = input("结束日期（YYYY-MM-DD）：").strip()
            show_records(filter_by_date_range(records, start, end))
        else:
            minimum = float(input("最小金额：").strip())
            maximum = float(input("最大金额：").strip())
            show_records(filter_by_amount_range(records, minimum, maximum))
    except ValueError as exc:
        print(f"筛选条件无效：{exc}")


def persistence_menu(records: list[dict], config: dict) -> None:
    print("\n--- 数据持久化 ---")
    print("1. 保存为 JSON")
    print("2. 保存为 CSV")
    print("3. 从 JSON 加载")
    print("4. 从 CSV 加载")
    choice = get_menu_choice("请选择：", {1, 2, 3, 4})
    try:
        if choice == 1:
            filename = input("文件名（默认 expenses.json）：").strip() or DEFAULT_DATA_FILE
            full_path = os.path.join(REDORD_DIR, filename)
            save_to_json(records, full_path)
            config.update(format="json", data_file=full_path)
            save_config(config)
        elif choice == 2:
            filename = input("文件名（默认 expenses.csv）：").strip() or "expenses.csv"
            full_path = os.path.join(REDORD_DIR, filename)
            save_to_csv(records, full_path)
            config.update(format="csv", data_file=full_path)
            save_config(config)
        elif choice == 3:
            filename = input("文件名（默认 expenses.json）：").strip() or DEFAULT_DATA_FILE
            full_path = os.path.join(REDORD_DIR, filename)
            loaded = load_from_json(full_path)
            if loaded or ask_yes_no("没有加载到有效记录，是否仍清空当前记录？(y/n)："):
                records[:] = loaded
            config.update(format="json", data_file=full_path)
            save_config(config)
        else:
            filename = input("文件名（默认 expenses.csv）：").strip() or "expenses.csv"
            full_path = os.path.join(REDORD_DIR, filename)
            loaded = load_from_csv(full_path)
            if loaded or ask_yes_no("没有加载到有效记录，是否仍清空当前记录？(y/n)："):
                records[:] = loaded
            config.update(format="csv", data_file=full_path)
            save_config(config)
    except OSError as exc:
        print(f"数据文件操作失败：{exc}")


def visualization_menu(records: list[dict]) -> None:
    print("\n--- 数据可视化 ---")
    print("1. 绘制类别消费占比饼图")
    print("2. 绘制类别消费柱状图")
    print("3. 绘制月度消费折线图")
    print("4. 绘制全部图表")
    choice = get_menu_choice("请选择：", {1, 2, 3, 4})
    try:
        if choice in {1, 4}:
            plot_pie(records)
        if choice in {2, 4}:
            plot_bar(records)
        if choice in {3, 4}:
            plot_line(records)
    except RuntimeError as exc:
        print(exc)
    except OSError as exc:
        print(f"保存图表失败：{exc}")


def load_startup_data(config: dict) -> list[dict]:
    if config["format"] == "csv":
        return load_from_csv(config["data_file"])
    return load_from_json(config["data_file"])


def set_monthly_budget(config: dict) -> None:
    while True:
        try:
            budget = float(input("请输入本月预算金额（元）：").strip())
            if not math.isfinite(budget) or budget < 0:
                print("预算必须是大于或等于 0 的有效数字。")
                continue
            config["budget"] = round(budget, 2)
            save_config(config)
            print(f"本月预算已设置为 {config['budget']:.2f} 元。")
            return
        except ValueError:
            print("请输入有效的数字预算。")
        except OSError as exc:
            print(f"保存预算配置失败：{exc}")
            return


def export_report_menu(records: list[dict]) -> None:
    default_filename = datetime.now().strftime("analysis_report_%Y%m%d_%H%M%S.csv")
    filename = input(f"报表文件名（默认 {default_filename}）：").strip()
    filename = filename or default_filename
    full_path = os.path.join(REDORD_DIR, filename)
    try:
        export_analysis_csv(records, full_path)
    except OSError as exc:
        print(f"导出统计报表失败：{exc}")


def main() -> None:
    config = load_config()
    records = load_startup_data(config)
    if records:
        print(f"已从 {config['data_file']} 加载 {len(records)} 条记录。")
    check_monthly_budget(records, config.get("budget"))

    while True:
        show_main_menu()
        choice = get_menu_choice("请选择功能：", {0, 1, 2, 3, 4, 5, 6, 7, 8})
        if choice == 1:
            add_records(records, ask_yes_no)
            check_monthly_budget(records, config.get("budget"))
        elif choice == 2:
            show_records(records)
        elif choice == 3:
            query_menu(records)
        elif choice == 4:
            show_analysis(records)
        elif choice == 5:
            visualization_menu(records)
        elif choice == 6:
            persistence_menu(records, config)
        elif choice == 7:
            set_monthly_budget(config)
            check_monthly_budget(records, config.get("budget"))
        elif choice == 8:
            export_report_menu(records)
        else:
            if records and ask_yes_no("退出前保存当前记录？(y/n)："):
                try:
                    if config["format"] == "csv":
                        save_to_csv(records, config["data_file"])
                    else:
                        save_to_json(records, config["data_file"])
                except OSError as exc:
                    print(f"保存数据失败：{exc}")
            print("感谢使用，再见！")
            break


if __name__ == "__main__":
    if "--cli" in sys.argv:
        main()
    else:
        from web_app import run_server

        run_server()

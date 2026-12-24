"""Console interaction helpers and the main menu."""


def show_main_menu() -> None:
    print("\n========== 校园消费记账系统 ==========")
    print("1. 添加消费记录")
    print("2. 查看全部记录")
    print("3. 按条件筛选")
    print("4. 统计分析")
    print("5. 数据可视化")
    print("6. 保存/加载数据")
    print("7. 设置月度预算")
    print("8. 导出统计报表")
    print("0. 退出")


def get_menu_choice(prompt: str, valid_choices: set[int]) -> int:
    while True:
        try:
            choice = int(input(prompt).strip())
            if choice in valid_choices:
                return choice
            print("选项超出范围，请重新输入。")
        except ValueError:
            print("请输入有效的数字选项。")


def ask_yes_no(prompt: str) -> bool:
    while True:
        answer = input(prompt).strip().lower()
        if answer in {"y", "yes", "是"}:
            return True
        if answer in {"n", "no", "否"}:
            return False
        print("请输入 y/是 或 n/否。")

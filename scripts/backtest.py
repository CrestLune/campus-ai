# -*- coding: utf-8 -*-
"""食堂午餐预测 · 离线回测脚本。

用途
    用留出法（hold-out）验证 backend/forecast.py 里预测方法的准确性，
    并与两个基线对照，证明「我们的预测到底准不准」。

用法（项目根目录执行）
    python scripts\\backtest.py
    python scripts\\backtest.py --window 2025-09-01:2025-11-14
    python scripts\\backtest.py --horizons 5,10,20

完全离线：只读 data/campus.db，不联网、不写库、不依赖第三方包。
"""
import argparse
import os
import sqlite3
import statistics
import sys
from datetime import date, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "campus.db")

#: 默认回测窗口，与前端演示用的快照窗口一致
DEFAULT_WINDOW = ("2025-09-01", "2025-11-14")
#: 默认验证集长度（天）
DEFAULT_HORIZONS = (5, 10, 20)

#: 混合模型的近期分量回看第几周开始/结束——**必须与 backend/forecast.py 的
#: HYBRID_RECENT_START_WEEK / HYBRID_RECENT_WEEKS 保持一致**，否则本脚本回测的
#: 就不再是产品里真正在跑的模型。改一边必须同步改另一边（tests/test_forecast.py 的
#: test_hybrid_recent_excludes_week_one 会守住库内的取值）。
BLEND_WEEK_START = 2
BLEND_WEEK_END = 4


# ---------------------------------------------------------------------------
# 排版工具（中文字符占两列宽，用 %-Ns 会错位）
# ---------------------------------------------------------------------------
def pad(text, width):
    """按显示宽度左对齐补空格（中文按 2 列算）。"""
    display = sum(2 if ord(ch) > 0x2E80 else 1 for ch in text)
    return text + " " * max(0, width - display)


def pad_left(text, width):
    """按显示宽度右对齐（数字用）。"""
    display = sum(2 if ord(ch) > 0x2E80 else 1 for ch in text)
    return " " * max(0, width - display) + text


# ---------------------------------------------------------------------------
# 数据加载
# ---------------------------------------------------------------------------
def load_cells(conn, date_from, date_to, time_slot="lunch"):
    """返回 (cells, hours)。

    cells: {(date_text, hour): people_count}，与 forecast.py 的 _scoped_cells 同口径。
    """
    rows = conn.execute(
        "SELECT record_date, record_hour, SUM(people_count) "
        "FROM meal_records "
        "WHERE time_slot = ? AND record_date >= ? AND record_date <= ? "
        "GROUP BY record_date, record_hour",
        (time_slot, date_from, date_to),
    ).fetchall()
    cells = {}
    for date_text, hour, people in rows:
        cells[(date_text, int(hour))] = people
    hours = sorted({hour for (_d, hour) in cells})
    return cells, hours


def daily_totals(cells):
    """{(date): 当日合计}，预测结果与真实值都按日合计比较。"""
    totals = {}
    for (date_text, _hour), people in cells.items():
        totals[date_text] = totals.get(date_text, 0) + people
    return totals


def weekday_of(date_text):
    """'YYYY-MM-DD' → 1..7（1=周一），与 forecast.py 的 _weekday_of 一致。"""
    year, month, day = map(int, date_text.split("-"))
    return date(year, month, day).isoweekday()


# ---------------------------------------------------------------------------
# 三个模型
# ---------------------------------------------------------------------------
def predict_additive(cells, hours, target_date):
    """忠实复现 forecast.py::_forecast_report 的加法模型。

    pred(t, h) = max(0, base + weekday_adjustment + hour_adjustment)
    再对 h 求和得到当日总量。
    """
    if not cells or not hours:
        return None
    values = list(cells.values())
    base = statistics.mean(values)

    target_weekday = weekday_of(target_date)
    weekday_samples = {}
    hour_samples = {}
    for (date_text, hour), people in cells.items():
        weekday_samples.setdefault(weekday_of(date_text), []).append(people)
        hour_samples.setdefault(hour, []).append(people)

    weekday_avg = {wd: statistics.mean(v) for wd, v in weekday_samples.items()}
    hour_avg = {hour: statistics.mean(v) for hour, v in hour_samples.items()}

    weekday_adjustment = weekday_avg.get(target_weekday, base) - base
    total = 0.0
    for hour in hours:
        hour_adjustment = hour_avg.get(hour, base) - base
        total += max(0.0, base + weekday_adjustment + hour_adjustment)
    return total


def predict_naive(daily, target_date):
    """朴素法：取上周同一天的实际值。"""
    year, month, day = map(int, target_date.split("-"))
    prev = (date(year, month, day) - timedelta(days=7)).isoformat()
    return daily.get(prev)


def predict_mean(daily, target_date):
    """历史均值基线：训练集所有日的平均。"""
    history = [value for key, value in daily.items() if key < target_date]
    return statistics.mean(history) if history else None


def predict_blend(daily, target_date):
    """改进模型：0.5 × 朴素法 + 0.5 × 第 2~4 周同星期几平均。

    近期分量**刻意不含第 1 周**：第 1 周就是朴素法那一天，重复计入会把同一个
    数据点的权重从 0.5 放大到 0.75，等于让模型过度依赖上周同日的偶然波动。

    回看区间用模块级常量 BLEND_WEEK_START / BLEND_WEEK_END，它们与
    backend/forecast.py 的 HYBRID_RECENT_START_WEEK / HYBRID_RECENT_WEEKS 一一对应：
    本脚本是「离线复现产品逻辑」，两边口径不一致，回测结论就没有意义。
    """
    naive = predict_naive(daily, target_date)
    year, month, day = map(int, target_date.split("-"))
    base_date = date(year, month, day)
    recent = [
        daily.get((base_date - timedelta(weeks=offset)).isoformat())
        for offset in range(BLEND_WEEK_START, BLEND_WEEK_END + 1)
    ]
    recent = [v for v in recent if v is not None]
    recent_avg = statistics.mean(recent) if recent else None
    if naive is None:
        return recent_avg
    if recent_avg is None:
        return naive
    return 0.5 * naive + 0.5 * recent_avg


MODELS = (
    ("加法模型（项目现状）", "additive"),
    ("朴素法（上周同日）", "naive"),
    ("历史均值基线", "mean"),
    ("混合模型（0.5朴素+0.5前2~4周）", "blend"),
)


# ---------------------------------------------------------------------------
# 回测主流程
# ---------------------------------------------------------------------------
def run_backtest(cells, hours, daily, horizon):
    """对一个 horizon 做回测，返回 {模型名: 指标}。"""
    all_dates = sorted(daily)
    holdout = all_dates[-horizon:]
    if not holdout:
        return None, []

    results = {name: {"ae": [], "ape": [], "se": []} for name, _key in MODELS}
    detail = []

    for target_date in holdout:
        actual = daily[target_date]
        row = {"date": target_date, "actual": actual}
        for name, key in MODELS:
            if key == "additive":
                train_cells = {
                    (d, h): p for (d, h), p in cells.items() if d < target_date
                }
                predicted = predict_additive(train_cells, hours, target_date)
            elif key == "naive":
                predicted = predict_naive(daily, target_date)
            elif key == "mean":
                predicted = predict_mean(daily, target_date)
            else:
                predicted = predict_blend(daily, target_date)

            row[key] = predicted
            if predicted is None or not actual:
                continue
            error = predicted - actual
            results[name]["ae"].append(abs(error))
            results[name]["ape"].append(abs(error) / actual)
            results[name]["se"].append(error ** 2)
        detail.append(row)

    metrics = {}
    for name, _key in MODELS:
        data = results[name]
        if not data["ae"]:
            continue
        metrics[name] = {
            "MAE": statistics.mean(data["ae"]),
            "MAPE": statistics.mean(data["ape"]) * 100,
            "RMSE": (sum(data["se"]) / len(data["se"])) ** 0.5,
        }
    return metrics, detail


def print_table(metrics, horizon):
    if not metrics:
        print("（窗口 %d 天：没有足够数据）" % horizon)
        return
    print("窗口 %d 天" % horizon)
    print(pad("模型", 30) + pad_left("MAE", 10) + pad_left("MAPE", 10) + pad_left("RMSE", 10))
    print("-" * 60)
    for name, _key in MODELS:
        if name not in metrics:
            continue
        item = metrics[name]
        print(
            pad(name, 30)
            + pad_left("%.1f" % item["MAE"], 10)
            + pad_left("%.2f%%" % item["MAPE"], 10)
            + pad_left("%.1f" % item["RMSE"], 10)
        )
    print()


def main():
    parser = argparse.ArgumentParser(description="食堂午餐人流预测·离线回测")
    parser.add_argument(
        "--window",
        default="%s:%s" % DEFAULT_WINDOW,
        help="回测数据窗口，格式 YYYY-MM-DD:YYYY-MM-DD（默认 %s:%s）" % DEFAULT_WINDOW,
    )
    parser.add_argument(
        "--horizons",
        default=",".join(str(h) for h in DEFAULT_HORIZONS),
        help="验证集长度（天），逗号分隔（默认 5,10,20）",
    )
    parser.add_argument("--db", default=DB_PATH, help="数据库路径（默认 data/campus.db）")
    args = parser.parse_args()

    date_from, _, date_to = args.window.partition(":")
    horizons = [int(item) for item in args.horizons.split(",") if item.strip()]

    if not os.path.exists(args.db):
        print("找不到数据库：%s" % args.db)
        print("请先执行：python scripts\\make_data.py 然后 python scripts\\import_data.py")
        return 1

    conn = sqlite3.connect(args.db)
    try:
        cells, hours = load_cells(conn, date_from, date_to)
    finally:
        conn.close()

    if not cells:
        print("窗口 %s ~ %s 内没有午餐记录。" % (date_from, date_to))
        return 1

    daily = daily_totals(cells)
    all_dates = sorted(daily)

    print("=" * 62)
    print("食堂午餐人流预测 · 留出法回测")
    print("=" * 62)
    print("数据窗口：%s ~ %s" % (date_from, date_to))
    print("有记录日：%d 天（%s ~ %s）" % (len(all_dates), all_dates[0], all_dates[-1]))
    print("样本单元：%d 个（日期 × 小时）" % len(cells))
    print("小时口径：%s" % ", ".join("%d点" % h for h in hours))
    print()

    summary = {}
    for horizon in horizons:
        if horizon >= len(all_dates):
            print("（窗口 %d 天超过可用天数 %d，跳过）" % (horizon, len(all_dates)))
            continue
        metrics, detail = run_backtest(cells, hours, daily, horizon)
        print_table(metrics, horizon)
        summary[horizon] = metrics

    if not summary:
        return 1

    # 主结论：以最短窗口为准
    main_horizon = min(summary)
    main_metrics = summary[main_horizon]
    additive = main_metrics.get("加法模型（项目现状）")
    naive = main_metrics.get("朴素法（上周同日）")
    blend = main_metrics.get("混合模型（0.5朴素+0.5前2~4周）")

    print("=" * 62)
    print("结论（以 %d 天窗口为准）" % main_horizon)
    print("=" * 62)
    if additive and naive:
        delta = additive["MAPE"] - naive["MAPE"]
        if delta > 0:
            print(
                "现有加法模型 MAPE %.2f%%，朴素法 %.2f%%，"
                "现有模型比朴素法差 %.2f 个百分点。" % (additive["MAPE"], naive["MAPE"], delta)
            )
        else:
            print(
                "现有加法模型 MAPE %.2f%%，朴素法 %.2f%%，"
                "现有模型优于朴素法 %.2f 个百分点。" % (additive["MAPE"], naive["MAPE"], -delta)
            )
    if blend and naive:
        improve = (naive["MAPE"] - blend["MAPE"]) / naive["MAPE"] * 100 if naive["MAPE"] else 0
        print(
            "混合模型 MAPE %.2f%%，相对朴素法提升 %.1f%%。"
            % (blend["MAPE"], improve)
        )
    print()
    print("提示：把上面的表格原样贴进技术文档，即为「预测有效性」的证据。")
    return 0


if __name__ == "__main__":
    sys.exit(main())

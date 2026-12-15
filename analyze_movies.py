#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
《2026 年度校园观影洞察报告》结课作业分析脚本
数据集：final_exam_movies.csv（200 行校园观影调研数据）
依次回答 4 道必答题：
    1. 数据体检与清洗（重复 / 缺失 / 异常）
    2. 电影类型排行（柱状图，观看人次 + 平均评分）
    3. 观影渠道占比（饼图）与人均花费（均值 / 中位数）
    4. 校园电影节策划建议的数据支撑
运行方式：python analyze_movies.py
依赖安装：pip install pandas matplotlib
"""

from pathlib import Path
import pandas as pd
import matplotlib

matplotlib.use("Agg")  # 无界面环境也能直接保存 PNG
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm


def setup_chinese_font():
    """自动挑选系统中可用的中文字体，避免图表出现小方框 □□□。"""
    candidates = [
        "SimHei", "Microsoft YaHei", "PingFang SC", "Hiragino Sans GB",
        "Noto Sans CJK SC", "Noto Sans CJK JP", "WenQuanYi Zen Hei", "Arial Unicode MS",
    ]
    available = {f.name for f in fm.fontManager.ttflist}
    for name in candidates:
        if name in available:
            plt.rcParams["font.sans-serif"] = [name]
            break
    else:
        plt.rcParams["font.sans-serif"] = ["SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False  # 正常显示负号


def main():
    setup_chinese_font()
    base = Path(__file__).parent
    csv_path = base / "final_exam_movies.csv"

    # ==================== 第 1 题：数据体检与清洗 ====================
    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    print("=" * 60)
    print("【第 1 题】数据体检与清洗")
    print("=" * 60)
    print(f"原始表格：{df.shape[0]} 行 × {df.shape[1]} 列")
    print("各列缺失值数量：")
    print(df.isna().sum().to_string())
    print("\n前 3 行预览：")
    print(df.head(3).to_string(index=False))

    n_raw = len(df)

    # (1) 按唯一 ID 去重
    before = len(df)
    df = df.drop_duplicates(subset=["record_id"], keep="first")
    removed_dup = before - len(df)

    # (2) 删除任一关键列存在空值的行
    before = len(df)
    df = df.dropna()
    removed_na = before - len(df)

    # (3) 剔除异常值：评分须在 (0, 10]，片长须在 (0, 300] 分钟
    before = len(df)
    df = df[(df["rating_10"] > 0) & (df["rating_10"] <= 10)
            & (df["duration_min"] > 0) & (df["duration_min"] <= 300)].copy()
    removed_out = before - len(df)

    n_clean = len(df)
    print("\n---- 清洗汇总 ----")
    print(f"剔除重复记录：{removed_dup} 条")
    print(f"剔除缺失记录：{removed_na} 条")
    print(f"剔除异常记录：{removed_out} 条（评分 99.5、片长 -120 等）")
    print(f"原始 {n_raw} 条 → 有效 {n_clean} 条（{n_raw} - {removed_dup} - {removed_na} - {removed_out} = {n_clean}）")

    clean_csv = base / "final_exam_movies_clean.csv"
    df.to_csv(clean_csv, index=False, encoding="utf-8-sig")
    print(f"已保存干净数据：{clean_csv.name}")

    # ==================== 第 2 题：电影类型排行（柱状图）====================
    print("\n" + "=" * 60)
    print("【第 2 题】电影类型排行：观看人次与平均评分")
    print("=" * 60)
    genre = (df.groupby("genre")
               .agg(观看人次=("record_id", "count"), 平均评分=("rating_10", "mean"))
               .sort_values("观看人次", ascending=False))
    genre["平均评分"] = genre["平均评分"].round(2)
    print(genre.to_string())

    top_genre = genre.index[0]
    top_cnt = int(genre.iloc[0]["观看人次"])
    best_genre = genre["平均评分"].idxmax()
    best_score = genre["平均评分"].max()

    # 图 1：观看人次柱状图（纵轴从 0 起步）+ 平均评分折线（右侧次坐标轴）
    fig, ax1 = plt.subplots(figsize=(9, 5.2))
    bars = ax1.bar(genre.index, genre["观看人次"], color="#0284C7", width=0.6, zorder=2)
    ax1.set_ylim(0, genre["观看人次"].max() * 1.25)
    ax1.set_ylabel("观看人次（人）", fontsize=11)
    ax1.grid(axis="y", linestyle="--", alpha=0.4, zorder=0)
    for bar, v, s in zip(bars, genre["观看人次"], genre["平均评分"]):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 0.4, f"{int(v)}人",
                 ha="center", fontsize=10)
    ax2 = ax1.twinx()
    ax2.plot(genre.index, genre["平均评分"], color="#DC2626", marker="o",
             linewidth=2, markersize=7, zorder=3)
    ax2.set_ylim(0, 10)
    ax2.set_ylabel("平均评分（10 分制）", fontsize=11, color="#DC2626")
    ax2.tick_params(axis="y", labelcolor="#DC2626")
    plt.title(f"{top_genre}片观看人次领跑：6 种电影类型人次与平均评分对比",
              fontsize=13, fontweight="bold", pad=12)
    fig.tight_layout()
    chart1 = base / "chart1_genre_rank.png"
    fig.savefig(chart1, dpi=200)
    plt.close(fig)
    print(f"[OK] 已生成图表：{chart1.name}")

    # ==================== 第 3 题：渠道占比饼图 + 人均花费 ====================
    print("\n" + "=" * 60)
    print("【第 3 题】观影渠道占比与人均花费（均值 / 中位数）")
    print("=" * 60)
    channel_cnt = df["watch_channel"].value_counts()
    channel_pct = (channel_cnt / channel_cnt.sum() * 100).round(1)
    for ch in channel_cnt.index:
        print(f"{ch}: {channel_cnt[ch]} 人，占比 {channel_pct[ch]}%")

    channel_cost = (df.groupby("watch_channel")["cost_yuan"]
                      .agg(均值="mean", 中位数="median", 人数="count").round(2))
    print("\n各渠道人均花费：")
    print(channel_cost.to_string())

    # 图 2：渠道占比饼图（自动标百分比）
    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    wedgeprops = dict(width=0.55, edgecolor="white", linewidth=2)
    wedges, texts, autotexts = ax.pie(
        channel_cnt.values,
        labels=channel_cnt.index,
        autopct=lambda p: f"{p:.1f}%",
        startangle=90,
        colors=["#0284C7", "#F59E0B", "#10B981"],
        wedgeprops=wedgeprops,
        textprops={"fontsize": 11},
    )
    for t in autotexts:
        t.set_fontsize(11)
        t.set_fontweight("bold")
    top_ch = channel_cnt.index[0]
    ax.set_title(f"{top_ch}占比最高：三种观影渠道占比分布",
                 fontsize=13, fontweight="bold", pad=12)
    fig.tight_layout()
    chart2 = base / "chart2_channel_pie.png"
    fig.savefig(chart2, dpi=200)
    plt.close(fig)
    print(f"[OK] 已生成图表：{chart2.name}")

    # 图 3（加分）：三种渠道人均花费均值 vs 中位数柱状图
    fig, ax = plt.subplots(figsize=(8, 5))
    x = range(len(channel_cost.index))
    w = 0.35
    b1 = ax.bar([i - w / 2 for i in x], channel_cost["均值"], w,
                label="均值", color="#0284C7")
    b2 = ax.bar([i + w / 2 for i in x], channel_cost["中位数"], w,
                label="中位数", color="#F59E0B")
    ax.set_ylim(0, max(channel_cost["均值"].max(), channel_cost["中位数"].max()) * 1.25)
    ax.set_xticks(list(x))
    ax.set_xticklabels(channel_cost.index)
    ax.set_ylabel("人均花费（元）", fontsize=11)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend()
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 0.5, f"{h:.1f}元",
                    ha="center", fontsize=9.5)
    ax.set_title("三种观影渠道人均花费：均值与中位数对比",
                 fontsize=13, fontweight="bold", pad=12)
    fig.tight_layout()
    chart3 = base / "chart3_channel_cost.png"
    fig.savefig(chart3, dpi=200)
    plt.close(fig)
    print(f"[OK] 已生成图表：{chart3.name}")

    # ==================== 第 4 题：策划建议的数据支撑 ====================
    print("\n" + "=" * 60)
    print("【第 4 题】校园电影节策划建议的数据支撑")
    print("=" * 60)
    print(f"① 人次最高类型：{top_genre}（{top_cnt} 人）；评分最高类型：{best_genre}（{best_score} 分）")
    print(f"② 占比最高渠道：{top_ch}（{channel_pct[top_ch]}%）")
    most_paid = channel_cost["均值"].idxmax()
    print(f"③ 人均花费最高渠道：{most_paid}（均值 ¥{channel_cost.loc[most_paid, '均值']}，"
          f"中位数 ¥{channel_cost.loc[most_paid, '中位数']}）")
    free_ch = channel_cost["均值"].idxmin()
    print(f"④ 人均花费最低渠道：{free_ch}（均值 ¥{channel_cost.loc[free_ch, '均值']}）")
    recommend_rate = (df["would_recommend"] == "是").mean() * 100
    print(f"⑤ 整体推荐意愿：{recommend_rate:.1f}% 的学生愿意推荐")

    print("\n[OK] 全部分析完成，共生成 3 张高清中文 PNG 图表。")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
从东方财富 / 天天基金拉取中国公募基金历史数据（依赖 akshare）。

示例:
  python fetch_fund_data.py --code 161725
  python fetch_fund_data.py --code 161725 --indicator 累计净值走势 -o nav.csv
  python fetch_fund_data.py --code 000509 --fund-type money -o money.csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="获取基金净值/收益历史数据")
    p.add_argument(
        "--code",
        required=True,
        help="基金代码（6 位数字，如 161725）",
    )
    p.add_argument(
        "--fund-type",
        choices=("open", "money"),
        default="open",
        help="open=股票/混合/债券/指数等开放式基金；money=货币基金",
    )
    p.add_argument(
        "--indicator",
        default="单位净值走势",
        help='开放式基金指标，常用: "单位净值走势"（默认）, "累计净值走势"',
    )
    p.add_argument(
        "--output",
        "-o",
        type=Path,
        help="保存为 CSV 的路径；省略则打印到标准输出",
    )
    p.add_argument(
        "--limit",
        type=int,
        metavar="N",
        help="只保留最近 N 条记录（按日期从新到旧截断后再按日期排序输出）",
    )
    return p.parse_args()


def main() -> int:
    args = _parse_args()
    code = args.code.strip()
    if not code.isdigit() or len(code) != 6:
        print("错误: --code 须为 6 位数字基金代码", file=sys.stderr)
        return 2

    try:
        import akshare as ak
    except ImportError:
        print("错误: 请先安装依赖: pip install -r requirements.txt", file=sys.stderr)
        return 1

    if args.fund_type == "money":
        df = ak.fund_money_fund_info_em(symbol=code)
    else:
        df = ak.fund_open_fund_info_em(
            symbol=code,
            indicator=args.indicator,
        )

    if df is None or df.empty:
        print(f"未获取到数据: code={code}, fund-type={args.fund_type}", file=sys.stderr)
        return 3

    df = df.copy()
    df.insert(0, "基金代码", code)

    date_col = None
    for c in ("净值日期", "报告日期", "日期"):
        if c in df.columns:
            date_col = c
            break
    if date_col and args.limit is not None and args.limit > 0:
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        df = df.sort_values(by=date_col, ascending=False).head(args.limit)
        df = df.sort_values(by=date_col, ascending=True).reset_index(drop=True)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(args.output, index=False, encoding="utf-8-sig")
        print(f"已写入 {args.output.resolve()}，共 {len(df)} 行", file=sys.stderr)
    else:
        print(df.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

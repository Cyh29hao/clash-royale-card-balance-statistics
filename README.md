# Clash Royale Card Balance Statistics

这是一个概率论与数理统计课程大作业项目：基于 RoyaleAPI 的真实对战数据，研究《皇室战争》中“卡牌平均强度”和“卡牌表现波动性”之间的关系，并用统计建模结果讨论卡牌平衡性。

## 核心问题

在当前版本的《皇室战争》中，卡牌的平均强度 \(X_i\) 与表现波动性 \(Y_i\) 是否存在正相关？如果强势卡牌通常也更不稳定，说明游戏更接近“风险-收益”平衡；如果强势卡牌又稳定，则可能存在破坏环境的“版本毒瘤”。

## 主要结论

- 数据覆盖 168 张卡牌，统计权重合计 39,429,252 场 matchup 样本。
- 加权 Pearson 相关系数为 `0.1476`，说明卡牌平均强度与表现波动性之间存在弱正向关联。
- 这个结果可以解释为：强势卡牌并不普遍稳定碾压，游戏的强度与稳定性在统计上基本脱钩，但方向上仍保留了一点“高收益伴随高风险”的平衡结构。

## Repository Layout

```text
.
├── data/
│   ├── card_balance_summary.csv       # clean public dataset
│   ├── card_balance_summary.xlsx      # same data for spreadsheet viewing
│   ├── card_balance_categories.csv    # derived card categories
│   └── analysis_summary.json          # reproduced core statistics
├── paper/
│   ├── clash_royale_card_balance_statistics.pdf
│   ├── report.tex
│   └── figures/
├── src/
│   ├── collect_matchups.py            # Selenium crawler for RoyaleAPI
│   └── analyze_balance.py             # reproducible analysis and plot script
├── requirements.txt
└── LICENSE
```

## Reproduce the Analysis

```bash
python -m venv .venv
pip install -r requirements.txt
python src/analyze_balance.py
```

The analysis script reads `data/card_balance_summary.csv`, regenerates the strength-volatility plot, writes `data/card_balance_categories.csv`, and reports the weighted correlation coefficient.

Data collection is intentionally separate:

```bash
python src/collect_matchups.py
```

The crawler uses Selenium + Edge and may require manual CAPTCHA recovery. Please respect RoyaleAPI's terms of service and rate limits.

## Notes

- The public PDF redacts the student ID from the original course submission.
- Clash Royale is a trademark of Supercell. This repository is an independent student analysis project and is not affiliated with or endorsed by Supercell or RoyaleAPI.


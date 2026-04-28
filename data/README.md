# Data

`card_balance_summary.csv` is the clean public dataset used by `src/analyze_balance.py`.

Columns:

- `Card`: RoyaleAPI card slug.
- `Xi_AvgWinRate`: weighted average matchup win rate, used as card strength \(X_i\).
- `Yi_Variance`: weighted variance of matchup win rate, used as performance volatility \(Y_i\).
- `Total_Battles`: total matchup battle count used as the statistical weight.

`card_balance_categories.csv` is generated from the analysis script. It classifies cards into:

- `High Risk Power`
- `Stable Performer`
- `Volatile Underdog`
- `Stable Underperformer`

The dataset was collected from RoyaleAPI Top Ranked card matchup pages on 2025-12-25 with a seven-day window.


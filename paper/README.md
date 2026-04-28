# Paper

- `clash_royale_card_balance_statistics.pdf` is the public report PDF with the student ID redacted.
- `report.tex` is the LaTeX source for the report. Its image paths point to `figures/`.
- `figures/` contains screenshots, plots, and appendix images used by the report.

To rebuild the report from source:

```bash
cd paper
xelatex report.tex
xelatex report.tex
```

The source uses `ctex`, so a LaTeX distribution with Chinese support is required.


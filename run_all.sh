#!/usr/bin/env bash
# Rebuilds every data artifact in the project from data/raw/ onwards.
set -e
python python/01_build_warehouse.py
python python/02_statistics.py
python python/03_build_cost_model.py
python python/04_build_figures.py
echo "Done."
echo "Memo PDF needs playwright: python python/06_build_memo_pdf.py"
echo "The Power BI report reads outputs/tables/ and data/processed/; refresh it in Power BI Desktop."

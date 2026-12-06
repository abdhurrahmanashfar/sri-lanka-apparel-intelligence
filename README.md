# Sri Lanka Apparel Intelligence Platform

Independent research and portfolio project. Not commissioned or endorsed by MAS Holdings.

## Overview
Enterprise-grade data science platform analysing genuine apparel industry data across six departments: manufacturing, quality, supply chain, HR, finance, sustainability.

## Quick start
```
pip install -r requirements.txt
python -c "from src.dataset_registry import write_registry; write_registry()"
python -m departments.manufacturing.ml
streamlit run app/dashboard/main.py
```

## Tests
```
pytest -q
ruff check .
```

## License
MIT (code only; third-party data governed by their licences).
EOF
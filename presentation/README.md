# Sri Lanka Apparel Intelligence Platform — Presentation

This folder contains the professional PowerPoint presentation and generation artifacts.

## Files

- `Sri_Lanka_Apparel_Intelligence_Presentation.pptx` — Main presentation (18 slides)
- `generate_presentation.py` — Reproducible generation script
- `graph_data_provenance.csv` — Data provenance for every chart
- `slide_content.md` — Slide-by-slide content summary
- `images/` — High-resolution chart PNGs (1600×900 @ 2x scale)

## Generation

```bash
cd presentation
python generate_presentation.py
```

Requires project environment with all dependencies installed.

## Data Provenance

Every chart in the presentation has traceable provenance in `graph_data_provenance.csv` including:
- Dataset name, publisher, source URL
- Raw row count and rows used by chart
- Exact columns and filters
- Aggregation method
- Measurement units and date range
- License information

## Disclaimer

This is an independent research and portfolio project. It is not commissioned, endorsed, or affiliated with MAS Holdings.

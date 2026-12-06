"""One-shot batch run (no UI): cleans all three starter files and writes every output file.

Usage:  python run_pipeline.py
Creates: data/cleaned/*_cleaned.csv, output/reports/*.json|csv, output/charts/*.png (for bookings, the primary dataset)
"""
from src import analyzer, data_cleaner, data_loader, exporter, visualizer

PRIMARY = "bookings_messy.csv"


def main():
    ref = data_loader.load_reference_tables()
    for name in data_loader.list_sample_files():
        df, _ = data_loader.load_sample(name)
        clean, logs = data_cleaner.run_pipeline(df, reference=ref)
        report = analyzer.build_report(df, clean, logs, ref, name)
        stem = name.rsplit(".", 1)[0]
        charts = visualizer.static_charts(clean, report, ref) if name == PRIMARY else None
        paths = exporter.write_outputs(stem, clean, report, charts)
        print(f"{name}: {len(df):,} -> {len(clean):,} rows | quality {report['original']['quality_score']}% -> "
              f"{report['cleaned']['quality_score']}% | wrote {len(paths)} files")


if __name__ == "__main__":
    main()

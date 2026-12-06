"""Optional terminal interface (text menu) that reuses the same engine as the dashboard.

Run:  python -m src.cli
"""
from pathlib import Path

from . import analyzer, data_cleaner, data_loader, exporter, visualizer

MENU = """
==============================================
  SAHULAT DATA CLEANER  (text menu)
==============================================
  1. Add / Load data
  2. View data
  3. Clean data
  4. View report
  5. Generate charts
  6. Export data
  7. Exit
"""


def parse_choice(text):
    """Return an int 1-7, or None for anything invalid (never raises)."""
    text = (text or "").strip()
    return int(text) if text.isdigit() and 1 <= int(text) <= 7 else None


def run_menu(input_fn=input, print_fn=print):
    state = {"df": None, "name": None, "clean": None, "logs": None, "report": None, "charts": None}
    ref = data_loader.load_reference_tables()
    while True:
        print_fn(MENU)
        choice = parse_choice(input_fn("Choose an option (1-7): "))
        if choice is None:
            print_fn("Invalid option - please type a number from 1 to 7.")
            continue
        try:
            if choice == 1:
                path = input_fn("CSV path (Enter = data/original/bookings_messy.csv): ").strip() \
                    or str(data_loader.ORIGINAL_DIR / "bookings_messy.csv")
                state["df"], _ = data_loader.load_csv_path(path)
                state.update(name=Path(path).stem, clean=None, report=None, charts=None)
                print_fn(f"Loaded {len(state['df']):,} rows x {state['df'].shape[1]} columns from {path}")
            elif state["df"] is None and choice in (2, 3, 4, 5, 6):
                print_fn("Please load a dataset first (option 1).")
            elif choice == 2:
                print_fn(state["df"].head().to_string())
                print_fn(f"\nShape: {state['df'].shape}\nColumns: {list(state['df'].columns)}")
                print_fn(f"Blank cells: {analyzer.missing_cells(state['df'])}")
            elif choice == 3:
                state["clean"], state["logs"] = data_cleaner.run_pipeline(state["df"], reference=ref,
                                                                         progress=lambda i, n, name: print_fn(f"  [{i}/{n}] {name}") if i < n else None)
                state["report"] = analyzer.build_report(state["df"], state["clean"], state["logs"], ref, state["name"])
                for l in state["logs"]:
                    print_fn(f"  - {l['name']}: corrected={l['corrected']} removed={l['removed']} flagged={l['flagged']}")
            elif choice in (4, 5, 6) and state["clean"] is None:
                print_fn("Please clean the data first (option 3).")
            elif choice == 4:
                r = state["report"]
                print_fn(f"Rows: {r['original']['rows']} -> {r['cleaned']['rows']} | quality score {r['original']['quality_score']}% -> {r['cleaned']['quality_score']}%")
                for i in r["issues"]:
                    print_fn(f"  {i['issue']:<30} before={i['before']:<5} after={i['after']:<5} {i['status']}")
                for s in r["insights"]:
                    print_fn(f"  * {s}")
            elif choice == 5:
                state["charts"] = visualizer.static_charts(state["clean"], state["report"], ref)
                paths = exporter.write_outputs(state["name"], state["clean"], state["report"], state["charts"])
                print_fn(f"Saved {len(state['charts'])} charts to output/charts/")
            elif choice == 6:
                paths = exporter.write_outputs(state["name"], state["clean"], state["report"], state["charts"])
                for k, p in paths.items():
                    print_fn(f"  saved {p}")
            elif choice == 7:
                print_fn("Goodbye!")
                return state
        except (data_loader.DataLoadError, ValueError, RuntimeError, OSError) as exc:
            print_fn(f"Error: {exc}")
        except Exception as exc:                        # never crash the menu, never hide the cause
            print_fn(f"Unexpected error ({type(exc).__name__}): {exc}")


if __name__ == "__main__":
    run_menu()

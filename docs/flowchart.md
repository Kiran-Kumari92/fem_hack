# Application Flowchart

Mermaid source (rendered image: `flowchart.png`). It follows the real code path:
`app.py` → `src/data_loader.py` → `src/data_cleaner.py` → `src/analyzer.py` → `src/visualizer.py` → `src/exporter.py`.

```mermaid
flowchart TD
    A([START: open dashboard]) --> B[/Load CSV: sample file or upload/]
    B --> C{Valid file?<br/>exists, .csv, readable, not empty}
    C -- No --> C1[Show friendly error message<br/>DataLoadError] --> B
    C -- Yes --> D[Inspect dataset<br/>shape, types, blanks, duplicates]
    D --> E[Identify data-quality problems<br/>detect_issues: duplicates, dates, prices,<br/>text variants, orphan IDs, blanks]
    E --> F[/User selects cleaning operations<br/>and previews changes/]
    F --> G{At least one<br/>operation selected?}
    G -- No --> G1[Warn user] --> F
    G -- Yes --> H[Apply operations on a COPY<br/>text, area, dates, price, duplicates, missing]
    H --> I{Operation error?}
    I -- Yes --> I1[Stop, show error + technical details] --> F
    I -- No --> J[Generate before-and-after comparison<br/>quality score, issues, corrected / removed / flagged]
    J --> K[Generate charts and insights<br/>Plotly interactive + Matplotlib PNG]
    K --> L{Chart or export<br/>error?}
    L -- Yes --> L1[Report the problem, continue with<br/>remaining outputs] --> M
    L -- No --> M[Export cleaned CSV, JSON report,<br/>summary CSV, PNG charts, ZIP]
    M --> N([END])
```

# Little Images Photography Order Merger
- Merges data from orders CSV file into master CSV file.
- Identifies matched, unmatched, and duplicate orders.
- Outputs all info to new CSV files. Does not modify input files.

## Usage
- Clone repo: `git clone <url>`
- cd into repo: `cd limg-order-merger`
- Install dependencies: `uv sync`
- Run: `uv run limg_order_merger`
- Build: `uv run pyinstaller --onefile --clean --name limg_order_merger src/limg_order_merger/app.py`

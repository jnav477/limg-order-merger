# Little Images Photography Order Merger
- Merges data from orders CSV file into master CSV file.
- Identifies matched, unmatched, and duplicate orders.
- Outputs all info to new CSV files. Does not modify input files.

## Usage
- Clone repo: `git clone <url>`
- cd into repo: `cd limg-order-merger`
- Install dependencies: `uv sync`
- Run: `uv run limg_order_merger`
- Build: `uv run pyinstaller --onefile --clean --name limg_order_merger src/limg_order_merger/__main__.py`

## Finding/configuring empty columns
Exporting to a CSV file adds blank columns that are not visible in the web app.

To find empty columns:
- Fill the first cell in each column with the name of that column (e.g. First Name, Last Name, etc.)
- Run find_empty_columns script: `uv run find_empty_columns`
- A list of empty columns will be printed to the console

Configuring the program to remove empty columns (TODO)
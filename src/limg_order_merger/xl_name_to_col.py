'''
Helper function, since xlsxwriter.utility does not include a reverse 'xl_name_to_col()'
'''
from xlsxwriter.utility import xl_cell_to_rowcol  # type: ignore[import-untyped]


def xl_name_to_col(col_letter: str) -> int:
    # Append '1' to form a valid cell reference (e.g., 'A1')
    _, col = xl_cell_to_rowcol(f"{col_letter}1")
    return col
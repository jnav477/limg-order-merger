from pandas import DataFrame, read_csv
from tkinter import Tk, filedialog
from xlsxwriter.utility import xl_col_to_name  # type: ignore[import-untyped]


def get_file_path() -> str:
    root = Tk()
    root.withdraw()
    return filedialog.askopenfilename(filetypes=[('CSV files', '.csv')], title='Select CSV file')


def find_empty_columns(df: DataFrame) -> list[str]:
    first_row = df.iloc[0]
    empty_column_numbers = first_row.index[first_row.isna()]
    empty_column_letters = [xl_col_to_name(col) for col in empty_column_numbers]
    return empty_column_letters


def main():
    try:
        file_path = get_file_path()
        df = read_csv(file_path, header=None)
        empty_columns = find_empty_columns(df)

        if not empty_columns:
            print("No empty columns found.")
        else:
            print(f"The following columns are empty: {empty_columns}")

    except Exception as e:
        print(e)

    finally:
        input("Press ENTER to close.")


if __name__ == "__main__":
    main()

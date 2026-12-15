from dataclasses import dataclass
from .xl_name_to_col import xl_name_to_col
from pandas import DataFrame, read_csv, merge
from datetime import datetime
from pathlib import Path
from pathvalidate import sanitize_filepath
from tkinter import Tk, filedialog
from showinfm.showinfm import show_in_file_manager
import traceback


COLUMN_HEADERS = [
    "First Name", "Last Name", "Student ID", "Notes1", "Class", "School",
    "Row", "Pos", "Main Image", "Env Image", "2nd Image", "3rd Image", "4th Image", "5th Image", "6th Image", "Notes2",
    "No Order PP", "CP", "CP+Act", "CP+Book Pack", "Group Photo", "PP/Sib PP", "25x20", "Cal", "Sib CP", "FMag", "Mini Cal", "Keyring", "Staff Pack", "Notes3"
]


def get_file_paths() -> tuple[str, str]:
    root = Tk()
    root.withdraw()

    master_file_path: str = filedialog.askopenfilename(
        filetypes=[('CSV files', '.csv')], title='Select MASTER csv file')
    if not master_file_path:
        raise ValueError("No master file was selected.")

    orders_file_path: str = filedialog.askopenfilename(
        filetypes=[('CSV files', '.csv')], title='Select ORDERS csv file')
    if not orders_file_path:
        raise ValueError("No orders file was selected.")

    return master_file_path, orders_file_path


def create_dataframe_from_csv(file_path: str) -> DataFrame:
    return read_csv(file_path, header=None)


def get_column_indices(column_letters: list[str]):
    return [xl_name_to_col(index) for index in column_letters]


def drop_empty_columns(df: DataFrame, empty_columns: list[int]) -> DataFrame:
    df.drop(columns=empty_columns, inplace=True)
    df = df.set_axis(range(len(df.columns)), axis=1) # Fix column numbers
    return df

def set_column_headers(df: DataFrame, column_headers: list[str]) -> DataFrame:
    # Remove extra columns not in column headers (e.g. extra columns in orders file)
    df = df.iloc[:, :len(column_headers)]

    # Pad extra columns on the right if not enough
    df = df.reindex(columns=range(len(column_headers)))

    df.columns = column_headers  # type: ignore[assignment]
    return df


def add_merge_key_column(df: DataFrame):
    # Merge Key for a given row is:
    # - First name + Last name + Class
    # - All lowercase
    # - Remove all spaces and non-alphabet characters
    merge_keys = (df["First Name"] + df["Last Name"] + df["Class"]) \
        .str.replace('[^a-zA-Z]', '', regex=True) \
        .str.lower()

    df.insert(loc=0, column="Merge Key", value=merge_keys)


def merge_school_data(master_df: DataFrame, orders_df: DataFrame) -> DataFrame:
    # jezrael's Merge Solution: https://stackoverflow.com/a/78665521/25681924
    # TODO: Reduce duplication
    # TODO: Take Notes3 from master
    COLS_TO_TAKE_FROM_MASTER = [
        "First Name", "Last Name", "Student ID", "Notes1", "Class", "School",
        "Row", "Pos", "Main Image", "Env Image", "2nd Image", "3rd Image", "4th Image", "5th Image", "6th Image", "Notes2",
    ]

    COLS_TO_TAKE_FROM_ORDERS = [
        "No Order PP", "CP", "CP+Act", "CP+Book Pack", "Group Photo", "PP/Sib PP", "25x20", "Cal", "Sib CP", "FMag", "Mini Cal", "Keyring", "Staff Pack", "Notes3"
    ]

    # Group duplicate orders (orders with the same "Merge Key") and sum items ordered
    sum_orders_df = orders_df \
        .groupby("Merge Key", as_index=False)[COLS_TO_TAKE_FROM_ORDERS] \
        .sum(min_count=1)

    merged_dataframe = merge(
        master_df.loc[:, COLS_TO_TAKE_FROM_MASTER],
        sum_orders_df.loc[:, COLS_TO_TAKE_FROM_ORDERS],
        how="left", left_on=master_df["Merge Key"], right_on=sum_orders_df["Merge Key"])

    merged_dataframe.rename(columns={"key_0": "Merge Key"}, inplace=True)
    return merged_dataframe


def get_unmatched_orders(orders_dataframe: DataFrame, merged_dataframe: DataFrame) -> DataFrame:
    # Note: You lose the order of the original dataframe (-jpp: https://stackoverflow.com/questions/50158152/subtracting-columns-based-on-key-column-in-pandas-dataframe)
    return orders_dataframe[~orders_dataframe["Merge Key"].isin(merged_dataframe["Merge Key"])]


def get_matched_orders(orders_dataframe: DataFrame, merged_dataframe: DataFrame) -> DataFrame:
    return orders_dataframe[orders_dataframe["Merge Key"].isin(merged_dataframe["Merge Key"])]


def get_duplicate_orders(orders_dataframe: DataFrame) -> DataFrame:
    return orders_dataframe[orders_dataframe.duplicated(subset=["Merge Key"], keep=False)]


def output_as_csv(merged_dataframe: DataFrame, unmatched_orders: DataFrame, matched_orders: DataFrame, duplicate_orders: DataFrame, original_master_filename: str):
    print(merged_dataframe.head())
    print(unmatched_orders.head())
    print(matched_orders.head())
    print(duplicate_orders.head())

    OUTPUT_FOLDER = Path.cwd() \
        / "output" \
        / f"{datetime.now().strftime(f"%Y.%m.%d-%H.%M.%S")}_{original_master_filename}"

    SANITIZED_OUTPUT_FOLDER = sanitize_filepath(OUTPUT_FOLDER)
    SANITIZED_OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

    merged_dataframe.to_csv(SANITIZED_OUTPUT_FOLDER / "OUTPUT.csv", index=False)
    unmatched_orders.to_csv(SANITIZED_OUTPUT_FOLDER / "UNMATCHED_ORDERS.csv", index=False)
    matched_orders.to_csv(SANITIZED_OUTPUT_FOLDER / "MATCHED_ORDERS.csv", index=False)
    duplicate_orders.to_csv(SANITIZED_OUTPUT_FOLDER / "DUPLICATE_ORDERS.csv", index=False)

    show_in_file_manager(SANITIZED_OUTPUT_FOLDER)


def main() -> None:
    try:
        master_file_path, orders_file_path = get_file_paths()

        master_df: DataFrame = create_dataframe_from_csv(master_file_path)
        orders_df: DataFrame = create_dataframe_from_csv(orders_file_path)

        EMPTY_COLUMN_LETTERS = ["G", "H", "S", "T"]
        empty_column_indices: list[int] = get_column_indices(EMPTY_COLUMN_LETTERS)
        master_df = drop_empty_columns(master_df, empty_column_indices)
        orders_df = drop_empty_columns(orders_df, empty_column_indices)

        master_df = set_column_headers(master_df, COLUMN_HEADERS)
        orders_df = set_column_headers(orders_df, COLUMN_HEADERS)

        add_merge_key_column(master_df)
        add_merge_key_column(orders_df)

        print(master_df.head())
        print(orders_df.head())

        merged_df: DataFrame = merge_school_data(master_df, orders_df)

        unmatched_orders: DataFrame = get_unmatched_orders(orders_df, merged_df)
        matched_orders: DataFrame = get_matched_orders(orders_df, merged_df)
        duplicate_orders: DataFrame = get_duplicate_orders(orders_df)

        # .stem returns file name without folders and extension
        output_as_csv(merged_df, unmatched_orders, matched_orders, duplicate_orders,
                      Path(master_file_path).stem)

    except Exception:
        print("An error occurred:")
        traceback.print_exc()
    finally:
        input("Press ENTER to close.")

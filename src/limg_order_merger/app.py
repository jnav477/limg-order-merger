from dataclasses import dataclass
from pandas import DataFrame, read_csv, merge
from datetime import datetime
from pathlib import Path
from pathvalidate import sanitize_filepath
from tkinter import Tk, filedialog
from argparse import ArgumentParser
from showinfm.showinfm import show_in_file_manager
import traceback


COLUMN_HEADERS = [
    "First Name", "Last Name", "Student ID", "Notes1", "Class", "School", "_G", "_H",
    "Row", "Pos", "Main Image", "Env Image", "2nd Image", "3rd Image", "4th Image", "5th Image", "6th Image", "Notes2", "_S", "_T",
    "No Order PP", "CP", "CP+Act", "CP+Book Pack", "Group Photo", "PP/Sib PP", "25x20", "Cal", "Sib CP", "FMag", "Mini Cal", "Keyring", "Staff Pack", "Notes3"
]


@dataclass
class SchoolData:
    master_dataframe: DataFrame
    orders_dataframe: DataFrame


def parse_args():
    parser = ArgumentParser()
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Enable verbose output')
    return parser.parse_args()


def get_file_paths() -> tuple[str, str]:
    root = Tk()
    root.withdraw()

    master_file_path: str = filedialog.askopenfilename(
        filetypes=[('.csvfiles', '.csv')], title='Select MASTER csv file')
    if not master_file_path:
        raise ValueError("No master file was selected.")

    orders_file_path: str = filedialog.askopenfilename(
        filetypes=[('.csvfiles', '.csv')], title='Select ORDERS csv file')
    if not orders_file_path:
        raise ValueError("No master file was selected.")

    return master_file_path, orders_file_path


def create_dataframes_from_csvs(master_file_path: str, orders_file_path: str) -> SchoolData:
    # Orders file has extra columns so `usecols` is used to only load columns that are in `COLUMN_HEADERS`
    master_dataframe: DataFrame = read_csv(
        master_file_path, header=None, names=COLUMN_HEADERS, usecols=range(len(COLUMN_HEADERS)))
    orders_dataframe: DataFrame = read_csv(
        orders_file_path, header=None, names=COLUMN_HEADERS, usecols=range(len(COLUMN_HEADERS)))
    return SchoolData(master_dataframe, orders_dataframe)


def drop_blank_columns(school_data: SchoolData):
    BLANK_COLUMNS = ["_G", "_H", "_S", "_T"]
    school_data.master_dataframe.drop(BLANK_COLUMNS, axis=1, inplace=True)
    school_data.orders_dataframe.drop(BLANK_COLUMNS, axis=1, inplace=True)


def add_merge_key_column(df: DataFrame):
    # mergeKey for a given row is:
    # - First name + Last name + Class
    # - All lowercase
    # - Remove all spaces and non-alphabet characters
    merge_keys = (df["First Name"] + df["Last Name"] + df["Class"]) \
        .str.replace('[^a-zA-Z]', '', regex=True) \
        .str.lower()

    df.insert(loc=0, column="mergeKey", value=merge_keys)


def merge_school_data(school_data: SchoolData) -> DataFrame:
    # jezrael's Merge Solution: https://stackoverflow.com/a/78665521/25681924
    # TODO: Reduce duplication
    COLS_TO_TAKE_FROM_MASTER = [
        "First Name", "Last Name", "Student ID", "Notes1", "Class", "School",
        "Row", "Pos", "Main Image", "Env Image", "2nd Image", "3rd Image", "4th Image", "5th Image", "6th Image", "Notes2",
    ]

    COLS_TO_TAKE_FROM_ORDERS = [
        "No Order PP", "CP", "CP+Act", "CP+Book Pack", "Group Photo", "PP/Sib PP", "25x20", "Cal", "Sib CP", "FMag", "Mini Cal", "Keyring", "Staff Pack", "Notes3"
    ]

    mdf = school_data.master_dataframe
    odf = school_data.orders_dataframe

    merged_dataframe = merge(
        mdf.loc[:, COLS_TO_TAKE_FROM_MASTER],
        odf.loc[:, COLS_TO_TAKE_FROM_ORDERS],
        how="left", left_on=mdf["mergeKey"], right_on=odf["mergeKey"])

    merged_dataframe.rename(columns={"key_0": "mergeKey"}, inplace=True)
    return merged_dataframe


def get_unmatched_orders(orders_dataframe: DataFrame, merged_dataframe: DataFrame) -> DataFrame:
    # Note: You lose the order of the original dataframe (-jpp: https://stackoverflow.com/questions/50158152/subtracting-columns-based-on-key-column-in-pandas-dataframe)
    return orders_dataframe[~orders_dataframe["mergeKey"].isin(merged_dataframe["mergeKey"])]


def get_matched_orders(orders_dataframe: DataFrame, merged_dataframe: DataFrame) -> DataFrame:
    return orders_dataframe[orders_dataframe["mergeKey"].isin(merged_dataframe["mergeKey"])]


def get_duplicate_orders(orders_dataframe: DataFrame) -> DataFrame:
    return orders_dataframe[orders_dataframe.duplicated(subset=["mergeKey"], keep=False)]


def output_as_csv(merged_dataframe: DataFrame, unmatched_orders: DataFrame, matched_orders: DataFrame, duplicate_orders: DataFrame, verbose: bool, original_master_filename: str):
    if not verbose:
        merged_dataframe.drop(["mergeKey"], axis=1, inplace=True)

    print(merged_dataframe.head())
    print(unmatched_orders.head())
    print(matched_orders.head())
    print(duplicate_orders.head())

    OUTPUT_FOLDER = Path(__file__).parent.resolve() \
        / "output" \
        / f"{datetime.now().strftime(f"%Y.%m.%d-%H.%M.%S")}_{original_master_filename}"

    SANITIZED_OUTPUT_FOLDER = sanitize_filepath(OUTPUT_FOLDER)
    SANITIZED_OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

    merged_dataframe.to_csv(SANITIZED_OUTPUT_FOLDER / "OUTPUT.csv",
                            index=False, header=verbose)
    unmatched_orders.to_csv(SANITIZED_OUTPUT_FOLDER / "UNMATCHED_ORDERS.csv",
                            index=False, header=verbose)
    matched_orders.to_csv(SANITIZED_OUTPUT_FOLDER / "MATCHED_ORDERS.csv",
                          index=False, header=verbose)
    duplicate_orders.to_csv(SANITIZED_OUTPUT_FOLDER / "DUPLICATE_ORDERS.csv",
                            index=False, header=verbose)

    show_in_file_manager(SANITIZED_OUTPUT_FOLDER)


def main():
    try:
        master_file_path, orders_file_path = get_file_paths()
        school_data = create_dataframes_from_csvs(
            master_file_path, orders_file_path)

        drop_blank_columns(school_data)

        add_merge_key_column(school_data.master_dataframe)
        add_merge_key_column(school_data.orders_dataframe)

        print(school_data.master_dataframe.head())
        print(school_data.orders_dataframe.head())

        merged_dataframe = merge_school_data(school_data)

        unmatched_orders = get_unmatched_orders(
            school_data.orders_dataframe, merged_dataframe)
        matched_orders = get_unmatched_orders(
            school_data.orders_dataframe, merged_dataframe)
        duplicate_orders = get_duplicate_orders(school_data.orders_dataframe)

        # .stem returns file name without folders and extension
        output_as_csv(merged_dataframe, unmatched_orders,
                      matched_orders, duplicate_orders, parse_args().verbose, Path(master_file_path).stem)

    except Exception:
        print("An error occurred:")
        traceback.print_exc()
    finally:
        input("Press ENTER to close.")


if __name__ == "__main__":
    main()

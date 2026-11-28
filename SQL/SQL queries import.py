 
import pandas as pd
import sqlparse
import re
from pathlib import Path
from sqlalchemy import create_engine, URL
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter

# --------------------------------------------------
# MySQL Connection
# --------------------------------------------------

connection_url = URL.create(
    "mysql+pymysql",
    username="root",
    password="np@2516",  # Keep your own MySQL password here
    host="localhost",
    database="uber"
)

engine = create_engine(connection_url)

# --------------------------------------------------
# File Locations
# --------------------------------------------------

folder = Path(__file__).parent
sql_files = sorted(folder.glob("*.sql"))

output_file = folder / "All_SQL_Results.xlsx"

index_data = []
total_exported = 0
total_failed = 0
total_skipped = 0

# --------------------------------------------------
# Export SQL Results
# --------------------------------------------------

with engine.connect() as connection:

    with pd.ExcelWriter(
        output_file,
        engine="openpyxl"
    ) as writer:

        for sql_file in sql_files:

            print(f"\nProcessing: {sql_file.name}")

            sql_text = sql_file.read_text(
                encoding="utf-8"
            )

            queries = sqlparse.split(sql_text)

            query_number = 0
            pending_question = None

            for query in queries:

                # --------------------------------------
                # Extract question comments
                # --------------------------------------

                comments = re.findall(
                    r"^\s*--\s*(.*?)\s*$",
                    query,
                    flags=re.MULTILINE
                )

                for comment in comments:

                    cleaned_comment = re.sub(
                        r"[-=]{3,}",
                        " ",
                        comment
                    ).strip()

                    if cleaned_comment:
                        pending_question = cleaned_comment

                # --------------------------------------
                # Remove comments from SQL
                # --------------------------------------

                clean_query = sqlparse.format(
                    query,
                    strip_comments=True
                ).strip()

                if not clean_query:
                    continue

                query_number += 1

                question = pending_question or (
                    f"Query {query_number}"
                )

                try:

                    # ----------------------------------
                    # Execute SQL query
                    # ----------------------------------

                    # Escape percent signs for MySQL driver
                    sql_for_execution = clean_query.replace(
                        "%",
                        "%%"
                    )

                    result = connection.exec_driver_sql(
                        sql_for_execution
                    )

                    # Skip queries that return no table
                    if not result.returns_rows:

                        total_skipped += 1

                        print(
                            f"Skipped (no result set): "
                            f"{sql_file.name}, "
                            f"Query {query_number}"
                        )

                        continue

                    # ----------------------------------
                    # Fetch query results
                    # ----------------------------------

                    rows = result.fetchall()
                    columns = result.keys()

                    df = pd.DataFrame(
                        rows,
                        columns=columns
                    )

                    # ----------------------------------
                    # Create Excel worksheet
                    # ----------------------------------

                    sheet_name = (
                        f"Q{total_exported + 1:03d}"
                    )

                    worksheet = writer.book.create_sheet(
                        sheet_name
                    )

                    # ----------------------------------
                    # Write business question
                    # ----------------------------------

                    worksheet["A1"] = question

                    worksheet["A1"].font = Font(
                        bold=True,
                        size=14
                    )

                    worksheet["A1"].alignment = Alignment(
                        wrap_text=True,
                        vertical="center"
                    )

                    worksheet.merge_cells(
                        start_row=1,
                        start_column=1,
                        end_row=1,
                        end_column=max(len(df.columns), 1)
                    )

                    worksheet.row_dimensions[1].height = 40

                    # ----------------------------------
                    # Write result table
                    # ----------------------------------

                    df.to_excel(
                        writer,
                        sheet_name=sheet_name,
                        index=False,
                        startrow=2
                    )

                    # ----------------------------------
                    # Format headers
                    # ----------------------------------

                    for cell in worksheet[3]:

                        cell.font = Font(
                            bold=True
                        )

                        cell.alignment = Alignment(
                            wrap_text=True
                        )

                    # ----------------------------------
                    # Adjust column widths
                    # ----------------------------------

                    for col_num, column_name in enumerate(
                        df.columns,
                        start=1
                    ):

                        column_letter = get_column_letter(
                            col_num
                        )

                        max_length = len(
                            str(column_name)
                        )

                        for value in df[column_name]:

                            if value is not None:

                                max_length = max(
                                    max_length,
                                    len(str(value))
                                )

                        worksheet.column_dimensions[
                            column_letter
                        ].width = min(
                            max_length + 3,
                            35
                        )

                    # ----------------------------------
                    # Freeze headers and add filter
                    # ----------------------------------

                    worksheet.freeze_panes = "A4"

                    if len(df.columns) > 0:

                        last_column = get_column_letter(
                            len(df.columns)
                        )

                        last_row = len(df) + 3

                        worksheet.auto_filter.ref = (
                            f"A3:{last_column}{last_row}"
                        )

                    # ----------------------------------
                    # Add information to Query Index
                    # ----------------------------------

                    index_data.append({
                        "Excel Sheet": sheet_name,
                        "SQL Script": sql_file.name,
                        "Query Number": query_number,
                        "Business Question": question,
                        "Rows Returned": len(df),
                        "SQL Query": clean_query
                    })

                    total_exported += 1

                    print(
                        f"Exported: {sheet_name} | "
                        f"Rows: {len(df)}"
                    )

                    # Reset question after export
                    pending_question = None

                except Exception as error:

                    total_failed += 1

                    print(
                        f"ERROR in {sql_file.name}, "
                        f"Query {query_number}: {error}"
                    )

        # --------------------------------------------------
        # Create Query Index
        # --------------------------------------------------

        index_df = pd.DataFrame(index_data)

        index_df.to_excel(
            writer,
            sheet_name="Query_Index",
            index=False
        )

        worksheet = writer.sheets[
            "Query_Index"
        ]

        worksheet.column_dimensions["A"].width = 15
        worksheet.column_dimensions["B"].width = 35
        worksheet.column_dimensions["C"].width = 15
        worksheet.column_dimensions["D"].width = 65
        worksheet.column_dimensions["E"].width = 15
        worksheet.column_dimensions["F"].width = 100

        worksheet.freeze_panes = "A2"

        worksheet.auto_filter.ref = (
            worksheet.dimensions
        )

        for cell in worksheet[1]:

            cell.font = Font(
                bold=True
            )

            cell.alignment = Alignment(
                wrap_text=True
            )

# --------------------------------------------------
# Final Summary
# --------------------------------------------------

print("\nExport completed!")
print(f"Total queries exported: {total_exported}")
print(f"Total queries failed: {total_failed}")
print(f"Total queries skipped: {total_skipped}")
print(f"Excel file: {output_file}")

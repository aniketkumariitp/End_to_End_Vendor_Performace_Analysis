import pandas as pd
from sqlalchemy import create_engine

# -----------------------------------------------------------
# FUNCTION 1: Create Vendor Summary From Multiple Tables
# -----------------------------------------------------------

def create_vendor_summary(conn):
    """
    This function merges purchases, sales, freight, and price tables 
    to generate the vendor_sales_summary dataframe.
    """

    query = """
        WITH FreightSummary AS (
            SELECT
                "VendorNumber",
                SUM("Freight") AS "FreightCost"
            FROM vendor_invoice
            GROUP BY "VendorNumber"
        ),

        PurchaseSummary AS (
            SELECT
                p."VendorNumber",
                p."VendorName",
                p."Brand",
                p."Description",
                p."PurchasePrice",
                pp."Price" AS "ActualPrice",
                pp."Volume",
                SUM(p."Quantity") AS "TotalPurchaseQuantity",
                SUM(p."Dollars") AS "TotalPurchaseDollars"
            FROM purchases p
            JOIN purchase_prices pp
                ON p."Brand" = pp."Brand"
            WHERE p."PurchasePrice" > 0
            GROUP BY 
                p."VendorNumber",
                p."VendorName",
                p."Brand",
                p."Description",
                p."PurchasePrice",
                pp."Price",
                pp."Volume"
        ),

        SalesSummary AS (
            SELECT
                "VendorNo",
                "Brand",
                SUM("SalesQuantity") AS "TotalSalesQuantity",
                SUM("SalesDollars") AS "TotalSalesDollars",
                SUM("SalesPrice") AS "TotalSalesPrice",
                SUM("ExciseTax") AS "TotalExciseTax"
            FROM sales
            GROUP BY "VendorNo", "Brand"
        )

        SELECT
            ps."VendorNumber",
            ps."VendorName",
            ps."Brand",
            ps."Description",
            ps."PurchasePrice",
            ps."ActualPrice",
            ps."Volume",
            ps."TotalPurchaseQuantity",
            ps."TotalPurchaseDollars",
            ss."TotalSalesQuantity",
            ss."TotalSalesDollars",
            ss."TotalSalesPrice",
            ss."TotalExciseTax",
            fs."FreightCost"
        FROM PurchaseSummary ps
        LEFT JOIN SalesSummary ss
            ON ps."VendorNumber" = ss."VendorNo"
            AND ps."Brand" = ss."Brand"
        LEFT JOIN FreightSummary fs
            ON ps."VendorNumber" = fs."VendorNumber"
        ORDER BY ps."TotalPurchaseDollars" DESC;
    """

    return pd.read_sql_query(query, conn)


# -----------------------------------------------------------
# FUNCTION 2: Clean the Data and Add Metrics
# -----------------------------------------------------------

def clean_data(df):
    """
    Cleans the vendor summary dataframe and adds new KPI columns.
    """

    # Convert Volume to float
    df["Volume"] = df["Volume"].astype(float)

    # Fill missing values
    df.fillna(0, inplace=True)

    # Remove unwanted spaces
    df["VendorName"] = df["VendorName"].str.strip()
    df["Description"] = df["Description"].str.strip()

    # New Calculated Columns
    df["GrossProfit"] = df["TotalSalesDollars"] - df["TotalPurchaseDollars"]

    df["ProfitMargin"] = (
        (df["GrossProfit"] / df["TotalSalesDollars"]) * 100
    ).replace([float("inf"), -float("inf")], 0)

    df["StockTurnover"] = (
        df["TotalSalesQuantity"] / df["TotalPurchaseQuantity"]
    ).replace([float("inf"), -float("inf")], 0)

    df["SalesToPurchaseRatio"] = (
        df["TotalSalesDollars"] / df["TotalPurchaseDollars"]
    ).replace([float("inf"), -float("inf")], 0)

    return df


# -----------------------------------------------------------
# FUNCTION 3: Load Into Database
# -----------------------------------------------------------

def ingest_db(df, table_name, conn):
    df.to_sql(table_name, conn, if_exists="replace", index=False)


# -----------------------------------------------------------
# MAIN EXECUTION
# -----------------------------------------------------------

if __name__ == "__main__":

    # PostgreSQL connection example:
    # engine = create_engine("postgresql://username:password@localhost:5432/mydb")

    engine = create_engine("postgresql://postgres:1234@localhost:5432/inventory_db")

    print("Creating vendor summary...")
    summary_df = create_vendor_summary(engine)
    print(summary_df.head())

    print("Cleaning data...")
    clean_df = clean_data(summary_df)
    print(clean_df.head())

    print("Loading into database...")
    ingest_db(clean_df, "vendor_sales_summary", engine)

    print("Pipeline completed successfully!")

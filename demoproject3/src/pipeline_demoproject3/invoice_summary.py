"""demoproject3 invoice summary pipeline.

One small materialized view: a vendor-level invoice summary from the certified
gold.accounting tables, published to sandbox_accounting.demoproject3.
"""

from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.materialized_view()
def invoice_summary():
    invoices = spark.read.table("gold.accounting.fct_invoice")
    vendors = spark.read.table("gold.accounting.dim_vendor")

    return (
        invoices.join(vendors, "vendor_id", "left")
        .groupBy("vendor_id", "vendor_name")
        .agg(
            F.count("invoice_id").alias("invoice_count"),
            F.sum("amount").alias("total_amount"),
            F.sum(F.when(F.col("status") == "OPEN", F.col("amount")).otherwise(F.lit(0.0))).alias("open_amount"),
            F.max(F.col("due_date")).alias("next_due_date"),
        )
    )

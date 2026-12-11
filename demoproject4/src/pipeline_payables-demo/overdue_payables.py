"""Gold: overdue, unpaid payables grouped by vendor.

Reads the bronze dataset defined in this same pipeline (invoices_raw) by its
name - no LIVE. prefix, no catalog qualification: the pipeline publishes into
the project schema it is configured with.
"""
from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.materialized_view(comment="Demo gold: overdue unpaid invoices by vendor")
def overdue_payables():
    invoices = spark.read.table("invoices_raw")
    return (
        invoices.filter(~F.col("paid") & (F.col("due_date") < F.current_date()))
        .groupBy("vendor")
        .agg(
            F.count("invoice_id").alias("overdue_invoices"),
            F.sum("amount").alias("overdue_amount"),
        )
        .orderBy(F.desc("overdue_amount"))
    )

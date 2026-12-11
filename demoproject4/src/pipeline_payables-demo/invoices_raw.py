"""Bronze: a tiny mock feed of invoices, one row per invoice.

Deterministic sample data so the pipeline always runs the same way - replace
the body of this function with a real source (streaming table, Auto Loader,
a REST load) when the project gets one.
"""
from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.table(comment="Demo bronze: one row per mock invoice")
def invoices_raw():
    return (
        spark.range(0, 50)
        .withColumnRenamed("id", "invoice_id")
        .withColumn("vendor", F.concat(F.lit("vendor-"), (F.col("invoice_id") % 10).cast("string")))
        .withColumn("amount", ((F.col("invoice_id") % 7) + 1) * 100.0)
        .withColumn("due_date", F.date_sub(F.current_date(), (F.col("invoice_id") % 30).cast("int")))
        .withColumn("paid", F.col("invoice_id") % 3 == 0)
    )

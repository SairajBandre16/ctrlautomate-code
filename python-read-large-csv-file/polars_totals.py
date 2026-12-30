import polars as pl

result = (
    pl.scan_csv("orders.csv")
    .group_by("country")
    .agg(
        pl.len().alias("orders"),
        (pl.col("quantity") * pl.col("unit_price")).sum().alias("revenue"),
    )
    .sort("country")
    .collect()  # Polars 2.x: the streaming engine is the default here
)
print(result.head(3))

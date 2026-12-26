"""第9、10章：HDFS に置いた表を開く。CSV は列の型を決めて読む"""

ORDERS = ("order_id long, user_id long, listing_id long, seller_id long, quantity int, item_amount long, "
          "shipping_fee long, tax long, total_amount long, status string, ordered_at timestamp, cancelled_at timestamp")
LISTINGS = "listing_id long, seller_id long, title string, description string, category string, price long, photos int, listed_on date"
CLICKS = "event_id string, type string, user_id long, listing_id long, device string, event_time timestamp, arrived_at timestamp"


def open_tables(spark):
    spark.read.csv("/shiosai/orders", header=True, schema=ORDERS).createOrReplaceTempView("orders")
    spark.read.csv("/shiosai/master/listings.csv", header=True, schema=LISTINGS).createOrReplaceTempView("listings")
    spark.read.json("/shiosai/clicks", schema=CLICKS).createOrReplaceTempView("clicks_json")

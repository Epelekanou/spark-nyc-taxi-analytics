import org.apache.spark.sql.SparkSession
import org.apache.spark.sql.functions._

object TaxiAnalysis {
  def main(args: Array[String]): Unit = {

    if (args.length < 2) {
      println("Usage: TaxiAnalysis <parquet_path> <output_path>")
      System.exit(1)
    }

    val dataPath   = args(0)
    val outputPath = args(1)

    val spark = SparkSession.builder()
      .appName("NYC-Taxi-Analysis")
      .getOrCreate()

    spark.sparkContext.setLogLevel("WARN")

    println("Loading NYC Taxi data...")
    val taxi = spark.read.parquet(dataPath)

    // ── helper: save a single-partition CSV ────────────────────────────────
    def saveCSV(df: org.apache.spark.sql.DataFrame, name: String): Unit = {
      df.coalesce(1)
        .write
        .mode("overwrite")
        .option("header", "true")
        .csv(s"$outputPath/$name")
      println(s"  Saved: $outputPath/$name")
    }

    println(s"Total trips: ${taxi.count()}")

    // ── 1. Busiest hours ───────────────────────────────────────────────────
    println("\n=== BUSIEST HOURS ===")
    val busyHours = taxi
      .withColumn("hour", hour(col("tpep_pickup_datetime")))
      .groupBy("hour")
      .agg(count("*").as("trips"))
      .orderBy("hour")

    busyHours.show(24)
    saveCSV(busyHours, "busiest_hours")

    // ── 2. Avg fare, tip, distance by hour ─────────────────────────────────
    println("\n=== AVG FARE AND TIP BY HOUR ===")
    val fareByHour = taxi
      .withColumn("hour", hour(col("tpep_pickup_datetime")))
      .groupBy("hour")
      .agg(
        count("*").as("trips"),
        round(avg("fare_amount"), 2).as("avg_fare"),
        round(avg("tip_amount"), 2).as("avg_tip"),
        round(avg("trip_distance"), 2).as("avg_distance")
      )
      .orderBy("hour")

    fareByHour.show(24)
    saveCSV(fareByHour, "fare_by_hour")

    // ── 3. Busiest day of week ─────────────────────────────────────────────
    println("\n=== BUSIEST DAY OF WEEK ===")
    val byDay = taxi
      .withColumn("day_of_week", date_format(col("tpep_pickup_datetime"), "EEEE"))
      .withColumn("day_num", dayofweek(col("tpep_pickup_datetime")))
      .groupBy("day_num", "day_of_week")
      .agg(count("*").as("trips"))
      .orderBy("day_num")

    byDay.show()
    saveCSV(byDay, "trips_by_day")

    // ── 4. Payment type distribution ───────────────────────────────────────
    println("\n=== PAYMENT TYPE DISTRIBUTION ===")
    val paymentLabels = Seq(
      (1, "Credit card"), (2, "Cash"), (3, "No charge"),
      (4, "Dispute"),     (5, "Unknown"), (6, "Voided")
    )
    val paymentMap = spark.createDataFrame(paymentLabels)
      .toDF("payment_type", "payment_label")

    val byPayment = taxi
      .groupBy("payment_type")
      .agg(count("*").as("trips"))
      .join(paymentMap, Seq("payment_type"), "left")
      .orderBy(desc("trips"))

    byPayment.show()
    saveCSV(byPayment, "payment_types")

    // ── 5. Tip percentage by hour (card payments only) ─────────────────────
    println("\n=== AVG TIP % BY HOUR ===")
    val tipByHour = taxi
      .filter(col("fare_amount") > 0 && col("payment_type") === 1)
      .withColumn("hour", hour(col("tpep_pickup_datetime")))
      .withColumn("tip_pct", col("tip_amount") / col("fare_amount") * 100)
      .groupBy("hour")
      .agg(
        round(avg("tip_pct"), 2).as("avg_tip_pct"),
        round(avg("tip_amount"), 2).as("avg_tip_usd")
      )
      .orderBy("hour")

    tipByHour.show(24)
    saveCSV(tipByHour, "tip_by_hour")

    // ── 6. Fare vs distance sample (for scatter plot) ──────────────────────
    println("\n=== FARE VS DISTANCE SAMPLE ===")
    val fareVsDist = taxi
      .filter(
        col("trip_distance") > 0 &&
        col("trip_distance") < 40 &&
        col("fare_amount") > 0 &&
        col("fare_amount") < 150
      )
      .select(
        round(col("trip_distance"), 1).as("distance_miles"),
        round(col("fare_amount"), 2).as("fare_amount")
      )
      .sample(fraction = 0.05, seed = 42)

    println(s"  Sample size: ${fareVsDist.count()} rows")
    saveCSV(fareVsDist, "fare_vs_distance")

    println(s"\n=== All results saved to: $outputPath ===")
    spark.stop()
  }
}
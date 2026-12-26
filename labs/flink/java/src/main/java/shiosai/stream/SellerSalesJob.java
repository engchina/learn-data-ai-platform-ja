package shiosai.stream;

import org.apache.flink.streaming.api.environment.StreamExecutionEnvironment;
import org.apache.flink.table.api.bridge.java.StreamTableEnvironment;
import org.apache.flink.types.Row;

/** 店ごとの累計を出し続けるジョブ（第29章）。引数：表の宣言を書いた SQL のファイル */
public class SellerSalesJob {
    public static void main(String[] args) throws Exception {
        StreamExecutionEnvironment env = StreamExecutionEnvironment.getExecutionEnvironment();
        StreamTableEnvironment tables = StreamTableEnvironment.create(env);
        Sql.create(tables, args[0]);
        tables.createTemporaryView("totals", tables.toDataStream(tables.sqlQuery(
                        "SELECT seller_id, type, total_amount FROM orders_events"))
                .keyBy(r -> r.<Long>getFieldAs("seller_id"))
                .process(new SellerSales()).name("SellerSales").uid("seller-sales")
                .returns(SellerSales.row()));
        tables.executeSql("INSERT INTO seller_sales SELECT seller_id, body FROM totals");
    }
}

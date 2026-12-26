package shiosai.live;

import java.nio.file.Files;
import java.nio.file.Path;
import org.apache.flink.streaming.api.datastream.DataStream;
import org.apache.flink.streaming.api.environment.StreamExecutionEnvironment;
import org.apache.flink.table.api.bridge.java.StreamTableEnvironment;
import org.apache.flink.types.Row;

/** 流通総額を足し続けるジョブ（第49章）。引数：表の宣言を書いた SQL のファイル */
public class GmvLiveJob {
    public static void main(String[] args) throws Exception {
        StreamExecutionEnvironment env = StreamExecutionEnvironment.getExecutionEnvironment();
        StreamTableEnvironment tables = StreamTableEnvironment.create(env);
        for (String statement : Files.readString(Path.of(args[0])).split(";\\s*\n")) {
            if (statement.contains("CREATE")) {
                tables.executeSql(statement);
            }
        }
        DataStream<Row> orders = tables.toDataStream(tables.sqlQuery(
                "SELECT order_id, amount, ordered_at, headers FROM orders_live"));
        tables.createTemporaryView("totals", orders
                .keyBy(r -> r.<Long>getFieldAs("order_id"))
                .process(new OnlyFirst()).name("OnlyFirst").uid("only-first").returns(orders.getType())
                .keyBy(r -> "all")
                .process(new RunningGmv()).name("RunningGmv").uid("running-gmv").returns(RunningGmv.OUT));
        tables.executeSql("INSERT INTO gmv_live SELECT order_id, gmv, orders, ordered_at, headers FROM totals");
    }
}

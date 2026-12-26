package shiosai.stream;

import org.apache.flink.streaming.api.environment.StreamExecutionEnvironment;
import org.apache.flink.streaming.api.functions.sink.v2.DiscardingSink;
import org.apache.flink.table.api.bridge.java.StreamTableEnvironment;

/** 状態を大きくして、置き場所とチェックポイントを試すジョブ（第27章）。引数：SQL のファイル、1 件ごとに休むミリ秒 */
public class ViewHistoryJob {
    public static void main(String[] args) throws Exception {
        StreamExecutionEnvironment env = StreamExecutionEnvironment.getExecutionEnvironment();
        StreamTableEnvironment tables = StreamTableEnvironment.create(env);
        Sql.create(tables, args[0]);
        Sql.clicks(tables)
                .filter(c -> c.userId != null)
                .keyBy(c -> c.userId)
                .process(new ViewHistory(Long.parseLong(args[1]))).name("ViewHistory").uid("view-history")
                .sinkTo(new DiscardingSink<>()).name("捨てる");
        env.execute("view-history");
    }
}

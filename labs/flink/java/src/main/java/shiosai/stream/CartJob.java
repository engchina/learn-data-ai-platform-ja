package shiosai.stream;

import org.apache.flink.api.common.typeinfo.Types;
import org.apache.flink.api.java.tuple.Tuple2;
import org.apache.flink.streaming.api.datastream.DataStream;
import org.apache.flink.streaming.api.environment.StreamExecutionEnvironment;
import org.apache.flink.table.api.bridge.java.StreamTableEnvironment;

/** 放棄されたかごを見つけるジョブ。読み書きの場所は SQL のファイルに、間の計算は Java に書く */
public class CartJob {
    public static void main(String[] args) throws Exception {
        StreamExecutionEnvironment env = StreamExecutionEnvironment.getExecutionEnvironment();
        StreamTableEnvironment tables = StreamTableEnvironment.create(env);
        Sql.create(tables, args[0]);
        DataStream<Click> clicks = Sql.clicks(tables);
        DataStream<Cart> abandoned = clicks
                .keyBy(c -> c.eventId)
                .process(new Audit()).name("Audit").uid("audit")
                .filter(c -> !c.type.equals("view"))
                .keyBy(c -> Tuple2.of(c.userId, c.listingId), Types.TUPLE(Types.LONG, Types.LONG))
                .process(new CartWatch()).name("CartWatch").uid("cart-watch");
        tables.createTemporaryView("found", abandoned);
        tables.executeSql("INSERT INTO carts_abandoned SELECT eventId, userId, listingId, "
                + "DATE_FORMAT(TO_TIMESTAMP_LTZ(cartTime, 3), 'yyyy-MM-dd HH:mm:ss.SSS') FROM found");
    }
}

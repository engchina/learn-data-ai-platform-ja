package shiosai.stream;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import org.apache.flink.streaming.api.datastream.DataStream;
import org.apache.flink.table.api.bridge.java.StreamTableEnvironment;

/** SQL のファイルに書いた表を、Java の流れとして使う */
class Sql {
    /** ファイルの CREATE 文を、順に動かす */
    static void create(StreamTableEnvironment tables, String file) throws IOException {
        for (String statement : Files.readString(Path.of(file)).split(";\\s*\n")) {
            if (statement.contains("CREATE")) {
                tables.executeSql(statement);
            }
        }
    }

    /** 表 clicks を読む。event_time は、表に書いたウォーターマークと一緒に、流れの時刻になる */
    static DataStream<Click> clicks(StreamTableEnvironment tables) {
        return tables.toDataStream(tables.sqlQuery("SELECT event_id, type, user_id, listing_id, late_ms, event_time FROM clicks"))
                .map(row -> {
                    Click c = new Click();
                    c.eventId = row.getFieldAs("event_id");
                    c.type = row.getFieldAs("type");
                    c.userId = row.getFieldAs("user_id");
                    c.listingId = row.getFieldAs("listing_id");
                    c.lateMs = ((Number) row.getField("late_ms")).longValue();
                    return c;
                }).returns(Click.class);
    }
}

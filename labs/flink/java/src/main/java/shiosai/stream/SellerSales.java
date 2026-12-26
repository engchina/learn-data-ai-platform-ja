package shiosai.stream;

import org.apache.flink.api.common.functions.OpenContext;
import org.apache.flink.api.common.state.ValueState;
import org.apache.flink.api.common.state.ValueStateDescriptor;
import org.apache.flink.api.common.typeinfo.TypeInformation;
import org.apache.flink.api.common.typeinfo.Types;
import org.apache.flink.streaming.api.functions.KeyedProcessFunction;
import org.apache.flink.types.Row;
import org.apache.flink.util.Collector;

/** 注文のイベントが届くたびに、店ごとの累計を足し、いまの値を出す（第29章）。キーは seller_id */
public class SellerSales extends KeyedProcessFunction<Long, Row, Row> {
    private transient ValueState<SellerTotal> total;

    @Override
    public void open(OpenContext context) {
        total = getRuntimeContext().getState(
                new ValueStateDescriptor<>("total", TypeInformation.of(SellerTotal.class)));
    }

    @Override
    public void processElement(Row event, Context ctx, Collector<Row> out) throws Exception {
        SellerTotal t = total.value() == null ? new SellerTotal() : total.value();
        t.add(event.getFieldAs("type"), event.<Long>getFieldAs("total_amount"));
        total.update(t);
        out.collect(Row.of(ctx.getCurrentKey(), t.toString()));
    }

    /** 出す行の形 */
    static TypeInformation<Row> row() {
        return Types.ROW_NAMED(new String[] {"seller_id", "body"}, Types.LONG, Types.STRING);
    }
}

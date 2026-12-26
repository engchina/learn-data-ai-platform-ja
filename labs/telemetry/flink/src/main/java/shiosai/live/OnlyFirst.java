package shiosai.live;

import java.time.Duration;
import org.apache.flink.api.common.functions.OpenContext;
import org.apache.flink.api.common.state.StateTtlConfig;
import org.apache.flink.api.common.state.ValueState;
import org.apache.flink.api.common.state.ValueStateDescriptor;
import org.apache.flink.api.common.typeinfo.Types;
import org.apache.flink.streaming.api.functions.KeyedProcessFunction;
import org.apache.flink.types.Row;
import org.apache.flink.util.Collector;

/** 同じ注文番号は、一度だけ通す（第55章）。客が送り直した注文を、二度数えないため。番号は 1 日覚える */
public class OnlyFirst extends KeyedProcessFunction<Long, Row, Row> {
    private transient ValueState<Boolean> seen;

    @Override
    public void open(OpenContext context) {
        ValueStateDescriptor<Boolean> state = new ValueStateDescriptor<>("seen", Types.BOOLEAN);
        state.enableTimeToLive(StateTtlConfig.newBuilder(Duration.ofDays(1)).build());
        seen = getRuntimeContext().getState(state);
    }

    @Override
    public void processElement(Row order, Context ctx, Collector<Row> out) throws Exception {
        if (seen.value() == null) {
            seen.update(true);
            out.collect(order);
        }
    }
}

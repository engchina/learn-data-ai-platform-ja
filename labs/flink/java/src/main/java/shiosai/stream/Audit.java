package shiosai.stream;

import java.time.Duration;
import org.apache.flink.api.common.accumulators.LongCounter;
import org.apache.flink.api.common.functions.OpenContext;
import org.apache.flink.api.common.state.ValueState;
import org.apache.flink.api.common.state.ValueStateDescriptor;
import org.apache.flink.api.common.typeinfo.Types;
import org.apache.flink.streaming.api.functions.KeyedProcessFunction;
import org.apache.flink.util.Collector;

/** 二度目に届いたイベントを捨て、重複と遅れの件数を数える。キーは event_id */
public class Audit extends KeyedProcessFunction<String, Click, Click> {
    static final long KEEP = Duration.ofMinutes(45).toMillis();   // 二度目が届くのは、遅くても 45 分後

    private transient ValueState<Boolean> seen;
    private final LongCounter unique = new LongCounter();
    private final LongCounter duplicates = new LongCounter();
    private final LongCounter late = new LongCounter();

    @Override
    public void open(OpenContext context) {
        seen = getRuntimeContext().getState(new ValueStateDescriptor<>("seen", Types.BOOLEAN));
        getRuntimeContext().addAccumulator("unique", unique);
        getRuntimeContext().addAccumulator("duplicates", duplicates);
        getRuntimeContext().addAccumulator("late-1min", late);
    }

    @Override
    public void processElement(Click click, Context ctx, Collector<Click> out) throws Exception {
        if (seen.value() != null) {
            duplicates.add(1);
            return;
        }
        seen.update(true);
        ctx.timerService().registerEventTimeTimer(ctx.timestamp() + KEEP);
        unique.add(1);
        if (click.lateMs >= 60_000) {
            late.add(1);
        }
        out.collect(click);
    }

    @Override
    public void onTimer(long now, OnTimerContext ctx, Collector<Click> out) throws Exception {
        seen.clear();
    }
}

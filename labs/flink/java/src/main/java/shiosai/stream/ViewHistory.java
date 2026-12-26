package shiosai.stream;

import org.apache.flink.api.common.functions.OpenContext;
import org.apache.flink.api.common.state.MapState;
import org.apache.flink.api.common.state.MapStateDescriptor;
import org.apache.flink.api.common.typeinfo.TypeInformation;
import org.apache.flink.api.common.typeinfo.Types;
import org.apache.flink.streaming.api.functions.KeyedProcessFunction;
import org.apache.flink.util.Collector;

/** 人ごとに、見た商品をすべて覚える（第27章）。消さないので、状態は増え続ける。キーは user_id */
public class ViewHistory extends KeyedProcessFunction<Long, Click, Integer> {
    /** 一つの商品について覚えること */
    public static class Seen {
        public int times;          // 何回見たか
        public long last;          // 最後に見た時刻
        public String eventId;     // 最後のイベント
    }

    private final long sleepMillis;
    private transient MapState<Long, Seen> seen;      // 商品 → 覚えること

    /** sleepMillis は、遅い処理をまねて、1 件ごとに休む時間。ふだんは 0 */
    public ViewHistory(long sleepMillis) {
        this.sleepMillis = sleepMillis;
    }

    @Override
    public void open(OpenContext context) {
        seen = getRuntimeContext().getMapState(
                new MapStateDescriptor<>("seen", Types.LONG, TypeInformation.of(Seen.class)));
    }

    @Override
    public void processElement(Click click, Context ctx, Collector<Integer> out) throws Exception {
        Seen s = seen.get(click.listingId);
        if (s == null) {
            s = new Seen();
        }
        s.times++;
        s.last = ctx.timestamp();
        s.eventId = click.eventId;
        seen.put(click.listingId, s);
        out.collect(s.times);
        if (sleepMillis > 0) {
            Thread.sleep(sleepMillis);
        }
    }
}

package shiosai.stream;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.apache.flink.api.common.accumulators.LongCounter;
import org.apache.flink.api.common.functions.OpenContext;
import org.apache.flink.api.common.state.MapState;
import org.apache.flink.api.common.state.MapStateDescriptor;
import org.apache.flink.api.common.typeinfo.Types;
import org.apache.flink.api.java.tuple.Tuple2;
import org.apache.flink.streaming.api.functions.KeyedProcessFunction;
import org.apache.flink.util.Collector;

/**
 * かごに入れてから 30 分以内に、同じ人が同じ商品を買わなかったら、そのかごを出す。
 * キーは（人、商品）。判断するのは、「30 分後」までのイベントが届き終えたとき。
 */
public class CartWatch extends KeyedProcessFunction<Tuple2<Long, Long>, Click, Cart> {
    static final long WAIT = Duration.ofMinutes(30).toMillis();

    private transient MapState<String, Long> carts;       // かごの event_id → 入れた時刻
    private transient MapState<Long, Boolean> purchases;  // 買った時刻
    private final LongCounter abandoned = new LongCounter();
    private final LongCounter tooLate = new LongCounter();

    @Override
    public void open(OpenContext context) {
        carts = getRuntimeContext().getMapState(new MapStateDescriptor<>("carts", Types.STRING, Types.LONG));
        purchases = getRuntimeContext().getMapState(new MapStateDescriptor<>("purchases", Types.LONG, Types.BOOLEAN));
        getRuntimeContext().addAccumulator("abandoned", abandoned);
        getRuntimeContext().addAccumulator("too-late", tooLate);
    }

    @Override
    public void processElement(Click click, Context ctx, Collector<Cart> out) throws Exception {
        long time = ctx.timestamp();
        if (time + WAIT <= ctx.timerService().currentWatermark()) {
            tooLate.add(1);                 // もう判断を終えた時刻のもの。使えない
            return;
        }
        // 同じイベントが二度届いても、同じ場所に書くだけなので、結果は変わらない
        if (click.type.equals("cart")) {
            carts.put(click.eventId, time);
        } else {
            purchases.put(time, true);
        }
        ctx.timerService().registerEventTimeTimer(time + WAIT);
    }

    @Override
    public void onTimer(long now, OnTimerContext ctx, Collector<Cart> out) throws Exception {
        List<String> done = new ArrayList<>();
        for (Map.Entry<String, Long> cart : carts.entries()) {
            long time = cart.getValue();
            if (time + WAIT > now) {
                continue;                   // まだ 30 分たっていない
            }
            boolean bought = false;
            for (long p : purchases.keys()) {
                bought |= time < p && p <= time + WAIT;
            }
            if (!bought) {
                abandoned.add(1);
                out.collect(new Cart(cart.getKey(), ctx.getCurrentKey().f0, ctx.getCurrentKey().f1, time));
            }
            done.add(cart.getKey());
        }
        for (String id : done) {
            carts.remove(id);
        }
        // 買った記録も、使い終えたら消す。消さないと、状態が増え続ける
        List<Long> old = new ArrayList<>();
        for (long p : purchases.keys()) {
            if (p + WAIT <= now) {
                old.add(p);
            }
        }
        for (long p : old) {
            purchases.remove(p);
        }
    }
}

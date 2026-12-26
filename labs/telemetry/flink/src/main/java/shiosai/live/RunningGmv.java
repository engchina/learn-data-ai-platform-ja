package shiosai.live;

import io.opentelemetry.api.trace.Span;
import io.opentelemetry.api.trace.SpanKind;
import io.opentelemetry.api.trace.Tracer;
import io.opentelemetry.context.propagation.TextMapGetter;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import org.apache.flink.api.common.functions.OpenContext;
import org.apache.flink.api.common.state.ValueState;
import org.apache.flink.api.common.state.ValueStateDescriptor;
import org.apache.flink.api.common.typeinfo.TypeInformation;
import org.apache.flink.api.common.typeinfo.Types;
import org.apache.flink.streaming.api.functions.KeyedProcessFunction;
import org.apache.flink.types.Row;
import org.apache.flink.util.Collector;

/** 注文が届くたびに、流通総額を足して出す。届いたトレースの続きを記録し、次へ渡す */
public class RunningGmv extends KeyedProcessFunction<String, Row, Row> {
    static final TypeInformation<Row> OUT = Types.ROW_NAMED(
            new String[] {"order_id", "gmv", "orders", "ordered_at", "headers"},
            Types.LONG, Types.LONG, Types.LONG, Types.DOUBLE,
            Types.MAP(Types.STRING, Types.PRIMITIVE_ARRAY(Types.BYTE)));
    private static final TextMapGetter<Map<String, byte[]>> GETTER = new TextMapGetter<>() {
        public Iterable<String> keys(Map<String, byte[]> h) {
            return h.keySet();
        }

        public String get(Map<String, byte[]> h, String key) {
            return h != null && h.get(key) != null ? new String(h.get(key), StandardCharsets.UTF_8) : null;
        }
    };

    private transient ValueState<Long> gmv;
    private transient ValueState<Long> orders;
    private transient Tracer tracer;

    @Override
    public void open(OpenContext context) {
        gmv = getRuntimeContext().getState(new ValueStateDescriptor<>("gmv", Types.LONG));
        orders = getRuntimeContext().getState(new ValueStateDescriptor<>("orders", Types.LONG));
        tracer = Telemetry.get().getTracer("gmv-live");
    }

    @Override
    public void processElement(Row order, Context ctx, Collector<Row> out) throws Exception {
        Map<String, byte[]> headers = order.getFieldAs("headers");
        io.opentelemetry.context.Context parent = Telemetry.get().getPropagators().getTextMapPropagator()
                .extract(io.opentelemetry.context.Context.root(), headers, GETTER);
        Span span = tracer.spanBuilder("orders-live process").setParent(parent)
                .setSpanKind(SpanKind.CONSUMER).startSpan();
        try {
            long sum = (gmv.value() == null ? 0 : gmv.value()) + order.<Long>getFieldAs("amount");
            long n = (orders.value() == null ? 0 : orders.value()) + 1;
            gmv.update(sum);
            orders.update(n);
            Map<String, byte[]> next = new HashMap<>();
            Telemetry.get().getPropagators().getTextMapPropagator().inject(parent.with(span), next,
                    (h, k, v) -> h.put(k, v.getBytes(StandardCharsets.UTF_8)));
            out.collect(Row.of(order.getField("order_id"), sum, n, order.getField("ordered_at"), next));
        } finally {
            span.end();
        }
    }
}

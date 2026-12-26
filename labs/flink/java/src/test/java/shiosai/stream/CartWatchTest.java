package shiosai.stream;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.List;
import org.apache.flink.api.common.typeinfo.Types;
import org.apache.flink.api.java.tuple.Tuple2;
import org.apache.flink.streaming.util.KeyedOneInputStreamOperatorTestHarness;
import org.apache.flink.streaming.util.ProcessFunctionTestHarnesses;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/** 時刻は、分で書く。ウォーターマークは、テストが自分で進める */
class CartWatchTest {
    KeyedOneInputStreamOperatorTestHarness<Tuple2<Long, Long>, Click, Cart> watch;

    @BeforeEach
    void open() throws Exception {
        watch = ProcessFunctionTestHarnesses.forKeyedProcessFunction(
                new CartWatch(), c -> Tuple2.of(c.userId, c.listingId), Types.TUPLE(Types.LONG, Types.LONG));
    }

    @AfterEach
    void close() throws Exception {
        watch.close();
    }

    void event(String id, String type, double minute) throws Exception {
        watch.processElement(new Click(id, type, 1, 10, 0), (long) (minute * 60_000));
    }

    void watermark(double minute) throws Exception {
        watch.processWatermark((long) (minute * 60_000));
    }

    List<String> abandoned() {
        return watch.extractOutputValues().stream().map(c -> c.eventId).toList();
    }

    @Test @DisplayName("30 分たっても買わなければ、出す")
    void notBought() throws Exception {
        event("c1", "cart", 0);
        watermark(29.9);
        assertEquals(List.of(), abandoned());
        watermark(30);
        assertEquals(List.of("c1"), abandoned());
    }

    @Test @DisplayName("ちょうど 30 分後に買えば、出さない")
    void boughtJustInTime() throws Exception {
        event("c1", "cart", 0);
        event("p1", "purchase", 30);
        watermark(100);
        assertEquals(List.of(), abandoned());
    }

    @Test @DisplayName("買ったイベントが、先に届いてもよい")
    void purchaseArrivesFirst() throws Exception {
        event("p1", "purchase", 5);
        event("c1", "cart", 0);
        watermark(100);
        assertEquals(List.of(), abandoned());
    }

    @Test @DisplayName("買った後に、また入れたかごは、別に数える")
    void cartAfterPurchase() throws Exception {
        event("c1", "cart", 0);
        event("p1", "purchase", 5);
        event("c2", "cart", 6);
        watermark(100);
        assertEquals(List.of("c2"), abandoned());
    }

    @Test @DisplayName("二度届いても、一度だけ出す")
    void duplicated() throws Exception {
        event("c1", "cart", 0);
        event("c1", "cart", 0);
        watermark(30);
        event("c1", "cart", 0);
        watermark(100);
        assertEquals(List.of("c1"), abandoned());
    }

    @Test @DisplayName("終わったら、状態を残さない")
    void stateIsCleared() throws Exception {
        event("c1", "cart", 0);
        event("p1", "purchase", 5);
        watermark(100);
        assertEquals(0, watch.numKeyedStateEntries());
        assertEquals(0, watch.numEventTimeTimers());
    }
}

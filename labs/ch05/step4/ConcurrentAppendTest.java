package shiosai.log;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class ConcurrentAppendTest {
    private static final int THREADS = 8;
    private static final int ORDERS = 200;

    @TempDir
    Path dir;

    /** 8 本のスレッドが、同じ注文を同時に送る。何本で送っても、書かれるのは 1 件のはず。 */
    @Test
    void 同じ注文を同時に送っても一件だけ書く() throws Exception {
        ExecutorService pool = Executors.newFixedThreadPool(THREADS);
        CyclicBarrier start = new CyclicBarrier(THREADS); // 全員がそろうまで待つ
        try (LogStore store = new LogStore(dir.resolve("log"))) {
            List<Future<?>> all = new ArrayList<>();
            for (int t = 0; t < THREADS; t++) {
                all.add(pool.submit(() -> {
                    for (int order = 0; order < ORDERS; order++) {
                        start.await();
                        store.append("order-" + order, "注文 " + order);
                    }
                    return null;
                }));
            }
            for (Future<?> f : all) {
                f.get();
            }
            assertEquals(ORDERS, store.size());
        } finally {
            pool.shutdownNow();
        }
    }
}

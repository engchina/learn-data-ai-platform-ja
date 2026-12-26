package shiosai.log;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.nio.file.Path;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class LogStoreTest {
    @TempDir
    Path dir;

    @Test
    void 同じ冪等キーは一度だけ書く() throws Exception {
        try (LogStore store = new LogStore(dir.resolve("log"))) {
            assertEquals(0, store.append("k1", "注文 1"));
            assertEquals(0, store.append("k1", "注文 1"));
            assertEquals(1, store.append("k2", "注文 2"));
            assertEquals(2, store.size());
        }
    }

    @Test
    void 開き直しても行と冪等キーが残る() throws Exception {
        try (LogStore store = new LogStore(dir.resolve("log"))) {
            store.append("k1", "注文 1");
        }
        try (LogStore store = new LogStore(dir.resolve("log"))) {
            assertEquals(0, store.append("k1", "注文 1"));
            assertEquals(List.of("k1\t注文 1"), store.read(0));
        }
    }

    @Test
    void フォロワーは持っていない行だけを足す() throws Exception {
        try (LogStore store = new LogStore(dir.resolve("log"))) {
            assertEquals(2, store.replicate(0, List.of("-\ta", "-\tb")));
            assertEquals(3, store.replicate(1, List.of("-\tb", "-\tc")));
            assertEquals(3, store.replicate(5, List.of("-\tz")));
            assertEquals(List.of("-\ta", "-\tb", "-\tc"), store.read(0));
        }
    }
}

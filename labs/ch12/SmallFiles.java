import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;

/** 第12章：同じ大きさのファイルを、100 個ずつのディレクトリーに分けてたくさん作る。引数：置き場所 個数 1 個のバイト数 */
public class SmallFiles {
    public static void main(String[] args) throws Exception {
        var top = new Path(args[0]);
        int count = Integer.parseInt(args[1]);
        var body = new byte[Integer.parseInt(args[2])];
        java.util.Arrays.fill(body, (byte) 'x');
        long began = System.nanoTime();
        AtomicInteger done = new AtomicInteger(), failed = new AtomicInteger();
        var reason = new java.util.concurrent.atomic.AtomicReference<String>();
        var pool = Executors.newFixedThreadPool(16);
        try (var fs = top.getFileSystem(new Configuration())) {
            for (int i = 0; i < count; i++) {
                var path = new Path(top, String.format("d%04d/f%02d", i / 100, i % 100));
                pool.submit(() -> {
                    try (var out = fs.create(path)) {
                        out.write(body);
                    } catch (java.io.IOException e) {
                        reason.compareAndSet(null, e.getMessage().split("\n")[0]);
                        return failed.incrementAndGet();
                    }
                    return done.incrementAndGet();
                });
            }
            pool.shutdown();
            pool.awaitTermination(1, java.util.concurrent.TimeUnit.HOURS);
        }
        System.out.printf("%s：%,d 個を %.0f 秒で書いた%n", top, done.get(), (System.nanoTime() - began) / 1e9);
        if (failed.get() > 0) {
            System.out.printf("書けなかった：%,d 個%n  %s%n", failed.get(), reason.get());
        }
    }
}

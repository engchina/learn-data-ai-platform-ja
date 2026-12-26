import java.time.LocalTime;
import java.time.temporal.ChronoUnit;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.FSDataOutputStream;
import org.apache.hadoop.fs.FileSystem;
import org.apache.hadoop.fs.Path;

/** 小さいファイルを次々に書き、いちばん長く待たされた時間を測る。引数：秒数 書く場所 [つながるまで待つミリ秒] */
public class Writer {
    public static void main(String[] args) throws Exception {
        long end = System.nanoTime() + Long.parseLong(args[0]) * 1_000_000_000L;
        Path dir = new Path(args[1]);
        int written = 0;
        int failed = 0;
        long longest = 0;
        LocalTime from = null;
        Configuration conf = new Configuration();
        if (args.length > 2) {
            conf.set("ipc.client.connect.timeout", args[2]);
        }
        try (FileSystem fs = dir.getFileSystem(conf)) {
            fs.delete(dir, true);
            for (int n = 0; System.nanoTime() < end; n++) {
                LocalTime began = LocalTime.now();
                long start = System.nanoTime();
                try (FSDataOutputStream out = fs.create(new Path(dir, "f" + n), false)) {
                    out.writeBytes("order " + n + "\n");
                    written++;
                } catch (Exception e) {
                    failed++;
                    System.out.println("失敗 f" + n + "：" + e.getClass().getSimpleName());
                }
                long took = (System.nanoTime() - start) / 1_000_000;
                if (took > longest) {
                    longest = took;
                    from = began;
                }
                Thread.sleep(100);
            }
            System.out.printf("書けた %d 件、失敗 %d 件%n", written, failed);
            System.out.printf("いちばん長い待ち %.1f 秒（%s から）%n", longest / 1000.0, from.truncatedTo(ChronoUnit.SECONDS));
            System.out.printf("HDFS にある %d 件%n", fs.listStatus(dir).length);
        }
    }
}

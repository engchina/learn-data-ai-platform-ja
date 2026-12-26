import java.nio.charset.StandardCharsets;
import java.time.LocalTime;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.FileStatus;
import org.apache.hadoop.fs.Path;

/** 第11章：止めるファイルができるまで、小さいファイルを書き、注文のファイルを読み続ける。引数：止めるファイル */
public class Traffic {
    static int[] ok = new int[2], ng = new int[2];
    static double[] worst = new double[2];
    static LocalTime[] at = new LocalTime[2];
    static final String[] NAME = {"書く", "読む"};

    interface Work { void run() throws Exception; }

    static void time(int kind, Work work) {
        LocalTime start = LocalTime.now();
        long began = System.nanoTime();
        try {
            work.run();
            ok[kind]++;
        } catch (Exception e) {
            ng[kind]++;
            System.out.println(start.truncatedTo(ChronoUnit.SECONDS) + " " + NAME[kind] + " 失敗 " + e.toString().split("\n")[0]);
        }
        double seconds = (System.nanoTime() - began) / 1e9;
        if (seconds > worst[kind]) {
            worst[kind] = seconds;
            at[kind] = start.truncatedTo(ChronoUnit.SECONDS);
        }
        if (seconds > 1) {
            System.out.printf("%s %s %.1f 秒待った%n", start.truncatedTo(ChronoUnit.SECONDS), NAME[kind], seconds);
        }
    }

    public static void main(String[] args) throws Exception {
        var stop = java.nio.file.Path.of(args[0]);
        var dir = new Path("/shiosai/traffic");
        try (var fs = dir.getFileSystem(new Configuration())) {
            fs.delete(dir, true);
            var orders = new ArrayList<FileStatus>(java.util.List.of(fs.listStatus(new Path("/shiosai/orders"))));
            for (int n = 0; !java.nio.file.Files.exists(stop); n++) {
                final int i = n;
                time(0, () -> {
                    try (var out = fs.create(new Path(dir, "f" + i))) {
                        out.write(("注文 " + i).getBytes(StandardCharsets.UTF_8));
                    }
                });
                time(1, () -> {
                    var file = orders.get(i % orders.size());
                    try (var in = fs.open(file.getPath())) {
                        if (in.readAllBytes().length != file.getLen()) {
                            throw new IllegalStateException("長さが違う " + file.getPath());
                        }
                    }
                });
                Thread.sleep(100);
            }
            for (int k = 0; k < 2; k++) {
                System.out.printf("%s：成功 %,d 回、失敗 %d 回、いちばん長い待ち %.1f 秒（%s から）%n", NAME[k], ok[k], ng[k], worst[k], at[k]);
            }
            System.out.printf("書いたファイルのうち、HDFS にある数 %,d%n", fs.listStatus(dir).length);
        }
    }
}

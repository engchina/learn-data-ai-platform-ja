package shiosai.log;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.Arrays;
import java.util.List;

/** フォロワーごとに一つのスレッドで行を送り、過半数が持っている位置（確定）を進める。 */
final class Leader {
    private final LogStore store;
    private final List<String> followers;
    private final int[] acked; // フォロワーごとの、持っていると分かっている行数
    private final HttpClient http = HttpClient.newBuilder()
            .version(HttpClient.Version.HTTP_1_1).connectTimeout(Duration.ofSeconds(1)).build();

    Leader(LogStore store, List<String> followers) {
        this.store = store;
        this.followers = followers;
        this.acked = new int[followers.size()];
    }

    void start() {
        for (int i = 0; i < followers.size(); i++) {
            int n = i;
            Thread thread = new Thread(() -> sendForever(n), "to-" + followers.get(n));
            thread.setDaemon(true);
            thread.start();
        }
    }

    private void sendForever(int n) {
        int next = store.size();
        boolean asked = false; // 起動の直後に一度、相手の行数を聞く
        while (true) {
            try {
                List<String> lines = store.read(next);
                if (lines.isEmpty() && asked) {
                    waitForLines(next);
                    continue;
                }
                HttpRequest request = HttpRequest
                        .newBuilder(URI.create("http://" + followers.get(n) + "/replicate?from=" + next))
                        .timeout(Duration.ofSeconds(2))
                        .POST(HttpRequest.BodyPublishers.ofString(String.join("\n", lines))).build();
                String reply = http.send(request, HttpResponse.BodyHandlers.ofString()).body();
                next = Integer.parseInt(reply); // 相手が持っている行数が、次に送る位置
                asked = true;
                synchronized (this) {
                    acked[n] = next;
                    notifyAll();
                }
            } catch (InterruptedException e) {
                return;
            } catch (Exception e) {
                pause(); // 届かなければ、少し待って同じところから送り直す
            }
        }
    }

    /** 過半数が持っている行数。リーダー自身も 1 台と数える。 */
    synchronized int committed() {
        int[] sizes = Arrays.copyOf(acked, acked.length + 1);
        sizes[acked.length] = store.size();
        Arrays.sort(sizes);
        return sizes[(sizes.length - 1) / 2];
    }

    /** offset の行が確定するまで待つ。時間切れなら false。 */
    synchronized boolean awaitCommit(int offset, long timeoutMillis) throws InterruptedException {
        long deadline = System.nanoTime() + timeoutMillis * 1_000_000;
        while (committed() <= offset) {
            long left = (deadline - System.nanoTime()) / 1_000_000;
            if (left <= 0) {
                return false;
            }
            wait(left);
        }
        return true;
    }

    synchronized void linesAdded() {
        notifyAll();
    }

    private synchronized void waitForLines(int next) throws InterruptedException {
        while (store.size() <= next) {
            wait();
        }
    }

    private static void pause() {
        try {
            Thread.sleep(200);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }
}

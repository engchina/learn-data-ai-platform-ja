package shiosai.log;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.HttpTimeoutException;
import java.time.Duration;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** 注文を 1 件ずつ送る。確定の返事が来なければ、同じ注文を送り直す。
 *  引数：送り先 最初の番号 件数 待つミリ秒 [--key] */
public final class Client {
    public static void main(String[] args) throws Exception {
        URI uri = URI.create(args[0] + "/append");
        int first = Integer.parseInt(args[1]);
        int count = Integer.parseInt(args[2]);
        Duration timeout = Duration.ofMillis(Long.parseLong(args[3]));
        boolean withKey = args.length > 4 && args[4].equals("--key");
        HttpClient http = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();

        int sent = 0;
        int timeouts = 0;
        int refused = 0;
        List<Long> millis = new ArrayList<>();
        for (int order = first; order < first + count; order++) {
            long start = System.nanoTime();
            while (true) {
                HttpRequest.Builder request = HttpRequest.newBuilder(uri).timeout(timeout)
                        .POST(HttpRequest.BodyPublishers.ofString("注文 " + order));
                if (withKey) {
                    request.header("Idempotency-Key", "order-" + order);
                }
                sent++;
                try {
                    if (http.send(request.build(), HttpResponse.BodyHandlers.ofString()).statusCode() == 200) {
                        break;
                    }
                    refused++;
                } catch (HttpTimeoutException e) {
                    timeouts++;
                }
            }
            millis.add((System.nanoTime() - start) / 1_000_000);
        }
        Collections.sort(millis);
        System.out.printf("注文 %d 件、送信 %d 回（時間切れ %d、確定せず %d）%n", count, sent, timeouts, refused);
        System.out.printf("確定まで：中央値 %d ミリ秒、最大 %d ミリ秒%n", millis.get(count / 2), millis.get(count - 1));
    }
}

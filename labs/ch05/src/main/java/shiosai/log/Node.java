package shiosai.log;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.List;
import java.util.concurrent.Executors;

/** 1 台のノード。環境変数 FOLLOWERS があればリーダー、なければフォロワーになる。 */
public final class Node {
    private static final long COMMIT_TIMEOUT_MS = 1000;

    public static void main(String[] args) throws IOException {
        LogStore store = new LogStore(Path.of(System.getenv().getOrDefault("LOG_FILE", "log.txt")));
        String followers = System.getenv().getOrDefault("FOLLOWERS", "");
        Leader leader = followers.isEmpty() ? null : new Leader(store, List.of(followers.split(",")));

        HttpServer server = HttpServer.create(new InetSocketAddress(8080), 0);
        server.setExecutor(Executors.newCachedThreadPool());
        server.createContext("/append", handle(e -> append(store, leader, e)));
        server.createContext("/replicate", handle(e -> replicate(store, e)));
        server.createContext("/log", handle(e -> reply(e, 200, text(store.read(0)))));
        server.createContext("/status", handle(e -> reply(e, 200, status(store, leader))));
        server.start();
        if (leader != null) {
            leader.start();
        }
        System.out.println((leader == null ? "フォロワー" : "リーダー") + "を始めました（" + store.size() + " 行）");
    }

    private static void append(LogStore store, Leader leader, HttpExchange e) throws Exception {
        if (leader == null) {
            reply(e, 409, "リーダーではありません\n");
            return;
        }
        String key = e.getRequestHeaders().getFirst("Idempotency-Key");
        int offset = store.append(key == null ? LogStore.NO_KEY : key, body(e).replace('\n', ' '));
        leader.linesAdded();
        if (leader.awaitCommit(offset, COMMIT_TIMEOUT_MS)) {
            reply(e, 200, "確定しました：位置 " + offset + "\n");
        } else {
            reply(e, 503, "時間内に確定しませんでした：位置 " + offset + "\n");
        }
    }

    private static void replicate(LogStore store, HttpExchange e) throws Exception {
        int from = Integer.parseInt(e.getRequestURI().getQuery().substring("from=".length()));
        String body = body(e);
        reply(e, 200, "" + store.replicate(from, body.isEmpty() ? List.of() : List.of(body.split("\n"))));
    }

    private static String status(LogStore store, Leader leader) {
        return leader == null
                ? "フォロワー  行数 " + store.size() + "\n"
                : "リーダー    行数 " + store.size() + "  確定 " + leader.committed() + "\n";
    }

    private static String text(List<String> lines) {
        return lines.isEmpty() ? "" : String.join("\n", lines) + "\n";
    }

    private static String body(HttpExchange e) throws IOException {
        return new String(e.getRequestBody().readAllBytes(), StandardCharsets.UTF_8);
    }

    private static void reply(HttpExchange e, int code, String text) throws IOException {
        byte[] bytes = text.getBytes(StandardCharsets.UTF_8);
        e.getResponseHeaders().set("Content-Type", "text/plain; charset=utf-8");
        e.sendResponseHeaders(code, bytes.length == 0 ? -1 : bytes.length);
        e.getResponseBody().write(bytes);
    }

    private interface Action {
        void run(HttpExchange e) throws Exception;
    }

    private static com.sun.net.httpserver.HttpHandler handle(Action action) {
        return e -> {
            try (e) {
                action.run(e);
            } catch (IOException x) {
                // 送り手が待ちきれずに接続を切った。書いた行はそのまま残る
            } catch (Exception x) {
                x.printStackTrace();
            }
        };
    }
}

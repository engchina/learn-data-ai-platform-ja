package shiosai.log;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/** 1 台分のログ。1 行が 1 件で、「冪等キー、タブ、本文」の形。後ろへ足すだけで、書き換えない。 */
public final class LogStore implements AutoCloseable {
    public static final String NO_KEY = "-";

    private final List<String> lines = new ArrayList<>();
    private final Map<String, Integer> offsets = new ConcurrentHashMap<>(); // 冪等キー → 位置
    private final FileChannel file;

    public LogStore(Path path) throws IOException {
        if (Files.exists(path)) {
            for (String line : Files.readAllLines(path)) {
                remember(line);
            }
        }
        file = FileChannel.open(path, StandardOpenOption.CREATE, StandardOpenOption.APPEND);
    }

    /** リーダーが使う。1 件を足し、その位置を返す。同じ冪等キーが来たら、足さずに前の位置を返す。 */
    public int append(String key, String body) throws IOException {
        if (!key.equals(NO_KEY)) {
            Integer done = offsets.get(key);
            if (done != null) {
                return done;
            }
        }
        return write(key + "\t" + body);
    }

    /** フォロワーが使う。from から始まる行を受け取り、まだ持っていない分だけを足す。 */
    public synchronized int replicate(int from, List<String> received) throws IOException {
        for (int i = 0; i < received.size(); i++) {
            if (from + i == lines.size()) {
                write(received.get(i));
            }
        }
        return lines.size();
    }

    public synchronized List<String> read(int from) {
        return from >= lines.size() ? List.of() : List.copyOf(lines.subList(from, lines.size()));
    }

    public synchronized int size() {
        return lines.size();
    }

    /** ディスクに書き終えてから、位置を返す。 */
    private synchronized int write(String line) throws IOException {
        file.write(ByteBuffer.wrap((line + "\n").getBytes(StandardCharsets.UTF_8)));
        file.force(false);
        return remember(line);
    }

    private synchronized int remember(String line) {
        lines.add(line);
        int offset = lines.size() - 1;
        String key = line.substring(0, line.indexOf('\t'));
        if (!key.equals(NO_KEY)) {
            offsets.put(key, offset);
        }
        return offset;
    }

    @Override
    public void close() throws IOException {
        file.close();
    }
}

package shiosai.stream;

/** クリックのイベント。起きた時刻は、Flink がイベントに付ける時刻（ctx.timestamp()）で持つ */
public class Click {
    public String eventId;
    public String type;       // view、cart、purchase
    public Long userId;       // ログインしていなければ null
    public Long listingId;
    public Long lateMs;       // 起きてから届くまでの時間

    public Click() {}

    public Click(String eventId, String type, long userId, long listingId, long lateMs) {
        this.eventId = eventId;
        this.type = type;
        this.userId = userId;
        this.listingId = listingId;
        this.lateMs = lateMs;
    }
}

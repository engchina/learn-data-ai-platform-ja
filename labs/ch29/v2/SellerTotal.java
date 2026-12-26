package shiosai.stream;

/** 店ごとの累計の 2 版：取消しの数を足した。残りは 1 版と同じ */
public class SellerTotal {
    public long events;      // 受け取ったイベントの数
    public long amount;      // 注文の金額の合計
    public long cancelled;   // 取消しの数（2 版で足した）

    public void add(String type, long yen) {
        events++;
        if (type.equals("placed")) {
            amount += yen;
        }
        if (type.equals("cancelled")) {
            cancelled++;
        }
    }

    @Override
    public String toString() {
        return "{\"version\": 2, \"events\": " + events + ", \"amount\": " + amount
                + ", \"cancelled\": " + cancelled + "}";
    }
}

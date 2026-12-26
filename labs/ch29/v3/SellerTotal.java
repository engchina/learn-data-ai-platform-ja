package shiosai.stream;

/** 店ごとの累計の 3 版：金額の型を、long から String に変えた */
public class SellerTotal {
    public long events;      // 受け取ったイベントの数
    public String amount = "0";   // 注文の金額の合計
    public long cancelled;   // 取消しの数（2 版で足した）

    public void add(String type, long yen) {
        events++;
        if (type.equals("placed")) {
            amount = String.valueOf(Long.parseLong(amount) + yen);
        }
        if (type.equals("cancelled")) {
            cancelled++;
        }
    }

    @Override
    public String toString() {
        return "{\"version\": 3, \"events\": " + events + ", \"amount\": " + amount
                + ", \"cancelled\": " + cancelled + "}";
    }
}

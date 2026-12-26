package shiosai.stream;

/** 店ごとの累計（第29章）。このクラスの形が、そのまま、保存される状態の形になる */
public class SellerTotal {
    public long events;      // 受け取ったイベントの数
    public long amount;      // 注文の金額の合計

    public void add(String type, long yen) {
        events++;
        if (type.equals("placed")) {
            amount += yen;
        }
    }

    @Override
    public String toString() {
        return "{\"version\": 1, \"events\": " + events + ", \"amount\": " + amount + "}";
    }
}

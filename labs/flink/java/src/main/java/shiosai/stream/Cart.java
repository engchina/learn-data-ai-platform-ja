package shiosai.stream;

/** 放棄されたかご */
public class Cart {
    public String eventId;
    public Long userId;
    public Long listingId;
    public Long cartTime;     // かごに入れた時刻（ミリ秒）

    public Cart() {}

    public Cart(String eventId, long userId, long listingId, long cartTime) {
        this.eventId = eventId;
        this.userId = userId;
        this.listingId = listingId;
        this.cartTime = cartTime;
    }
}

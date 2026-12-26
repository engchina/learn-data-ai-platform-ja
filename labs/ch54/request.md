# 依頼：店ごとの売上を、毎朝、分析担当に送る

いまの `sales.py` は、一日分の注文の CSV を読み、日と店ごとの売上を
SQLite の表 `daily_sales` に入れます。店の名前を付けた CSV を作り、
`send.sh` で送るところまでを、一つのコマンドでできるようにしてください。

- 呼び方：`python3 sales.py <注文の CSV> --db <DB のファイル>
  --sellers <出品者の CSV> --out <送る CSV>`
- 送る CSV の列：`day,seller_id,name,orders,amount`。金額の多い順。
- 出品者の CSV の列：`seller_id,name,kind,prefecture,registered_on,sold_count`
- 送るためのトークンは、環境変数 `SEND_TOKEN` に入っています。
- 表 `daily_sales` の形は変えないでください。

# 流通総額の画面の手引き

注文の道：`shop`（受付）→ トピック `orders-live` → Flink のジョブ `gmv-live` → トピック `gmv-live` → `gmv-view`（表示）。
`gmv-audit` は、`orders-live` を自分で足し、表示と比べている。

## はじめに、必ず

1. `look.sh now` で、いま起きていることを見る。知らせは、前の障害が直った後も、しばらく残る。
2. いま悪いのが「新しさ」なら「遅い」へ、「正しさ」なら「合わない」へ進む。前の障害は、後で調べる。

## 遅い

1. `look.sh pods shop` と `look.sh flink gmv-live` で、止まっている係がないかを見る。
2. 動いていれば、`look.sh slow` で遅い注文を選び、`look.sh trace` で、どこで時間を使ったかを見る。
3. 時間を使った所の設定を見る。Flink のジョブなら `look.sh sql gmv-live`。

## 合わない

1. `look.sh log gmv-audit` で、いつから、いくら違うかを見る。
2. 少ないなら読み飛ばし、多いなら二重を疑う。

## 測れない

1. `look.sh pods shop` で、`gmv-audit` と `otel-collector` を見る。

## 注文が来ない

1. `look.sh pods shop` で、`shop` の Pod とノードを見る。`Terminating` のまま動かないなら、ノードが返事をしていない。
2. `shop` が動いているなら、客の側か、途中の通信を疑う。

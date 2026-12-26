#!/usr/bin/env bash
# DAG と Spark のプログラムを、クラスターに載せ直す。何度動かしてもよい
#   labs/airflow/deploy.sh          載せて、dag-processor に読み直させる
#   labs/airflow/deploy.sh --only   載せるだけ（Airflow を建てる前）
cd "$(dirname "$0")" || exit 1
k() { kubectl --context kind-shiosai-a "$@"; }
put() {   # put <名前空間> <名前> <フォルダー>：フォルダーのファイルを、一つの ConfigMap にする
  k -n "$1" create configmap "$2" --from-file="$3" --dry-run=client -o yaml |
    k -n "$1" apply --server-side --force-conflicts -f - | sed 's/ .*//'
}
put airflow airflow-dags dags/
[ "$(ls jobs)" ] && put lakehouse airflow-jobs jobs/
[ "$1" = --only ] && exit
# Pod に届くまで、ふつうは 1 分ほどかかる。Pod に注釈を付けると、すぐに届く
pod=$(k -n airflow get pod -l component=dag-processor --sort-by=.metadata.creationTimestamp -o name | tail -1)
k -n airflow annotate "$pod" shiosai/deployed="$(date +%s)" --overwrite >/dev/null
want=$(cat dags/*.py | md5sum)
for _ in $(seq 60); do
  got=$(k -n airflow exec "$pod" -c dag-processor -- bash -c "cd dags; cat $(cd dags; echo *.py)" 2>/dev/null | md5sum)
  [ "$want" = "$got" ] && break; sleep 1
done
k -n airflow exec "$pod" -c dag-processor -- airflow dags reserialize 2>/dev/null | tail -0
echo "載せました"

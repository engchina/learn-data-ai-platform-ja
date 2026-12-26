#!/usr/bin/env bash
# 第21章：ノード shiosai-a-worker3 の中に、大きさの決まった領域を作る
#   disk.sh make 300M    作る       disk.sh grow 600M   広げる
#   disk.sh show         使用量     disk.sh remove      消す
# クラウドなら、ディスク（ボリューム）を作る・広げる操作にあたる
docker exec shiosai-a-worker3 bash -c '
  image=/var/shiosai-small.img dir=/mnt/shiosai-small
  device() { losetup -j "$image" | cut -d: -f1; }
  case $0 in
    make) truncate -s "$1" "$image" && mkfs.ext4 -q -m 0 "$image" &&
          mkdir -p "$dir" && mount -o loop "$image" "$dir" ;;
    grow) truncate -s "$1" "$image" && losetup -c "$(device)" &&
          resize2fs "$(device)" 2>/dev/null >&2 ;;
    remove) umount "$dir"; rm -f "$image"; exit ;;
  esac
  df -h --output=size,used,avail,pcent "$dir"' "$@"

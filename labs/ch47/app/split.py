"""第47章：利用者を分ける。サーバーも、集計の側も、この関数だけを使う"""
import hashlib


def bucket(salt, user_id):
    """0〜9,999 のどれか。同じ実験の同じ利用者なら、いつも同じ"""
    text = f"{salt}:{user_id}".encode()
    return int(hashlib.sha256(text).hexdigest()[:8], 16) % 10_000


def is_new(salt, user_id, percent):
    """新しい版を見せる人か。percent を増やしても、外れる人はいない"""
    return bucket(salt, user_id) < percent * 100

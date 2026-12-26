"""第32章：三つのタスクを同時に動かし、それぞれが別の Pod で動くことを見る"""
import os
import time

from airflow.sdk import dag, task


@dag(schedule=None, tags=["第32章"])
def first_pods():
    @task
    def where(number):
        pod = os.environ["HOSTNAME"]
        print(f"{number} 番のタスクは、Pod {pod} で動いています")
        time.sleep(20)
        return pod

    @task
    def summary(pods):
        pods = list(pods)
        print(f"{len(pods)} 個のタスクが、"
              f"{len(set(pods))} 個の Pod で動きました")

    summary(where.expand(number=[1, 2, 3]))


first_pods()

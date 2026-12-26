"""第41章：バケットに、保存の暗号化（SSE-S3）を設定する前と後で、同じ中身を置く（sse.sh から動かす）"""
import os

import boto3

s3 = boto3.client("s3", endpoint_url=f"http://127.0.0.1:{os.environ['PORT']}", region_name="us-east-1",
                  aws_access_key_id="lab", aws_secret_access_key=os.environ["RUSTFS_SECRET_KEY"])
body = b"1,user1@example.com\n" * 10_000
s3.create_bucket(Bucket="try")
s3.put_object(Bucket="try", Key="before", Body=body)
s3.put_bucket_encryption(Bucket="try", ServerSideEncryptionConfiguration={
    "Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]})
s3.put_object(Bucket="try", Key="after", Body=body)
for key in ("before", "after"):
    got = s3.get_object(Bucket="try", Key=key)
    print(f"API で読んだ {key}：暗号化 {got.get('ServerSideEncryption', 'なし')}、中身は{'同じ' if got['Body'].read() == body else '違う'}")

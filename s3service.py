import io
from io import BytesIO
import boto3
import os
from environs import Env
from fastapi.exceptions import HTTPException
from botocore.exceptions import ClientError

from settings import settings

AWS_ACCESS_KEY_ID = settings.AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY = settings.AWS_SECRET_ACCESS_KEY
AWS_Region = settings.AWS_REGION
S3_Bucket = settings.AWS_BUCKET


class S3Service:
    """
    S3 Service to get and upload files using boto3
    """

    def __init__(self) -> None:
        self.access_key = AWS_ACCESS_KEY_ID
        self.secret_key = AWS_SECRET_ACCESS_KEY
        self.region = AWS_Region
        self.bucket = S3_Bucket

        boto3.setup_default_session(region_name=self.region)

        # Configure S3 client for AWS or Minio-compatible storage
        if self.access_key and self.secret_key:
            # Local development with access keys
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=self.access_key,
                aws_secret_access_key=self.secret_key,
                region_name=self.region
            )
        else:
            # Production (ECS/EC2) - use IAM role
            self.s3_client = boto3.client(
                's3',
                region_name=self.region
            )

    async def upload_file(self, fileobject, name):
        """
        Upload file to S3
        """
        try:
            # Create bucket if it doesn't exist
            try:
                self.s3_client.head_bucket(Bucket=self.bucket)
            except ClientError:
                self.s3_client.create_bucket(Bucket=self.bucket)

            # Upload file
            self.s3_client.put_object(
                Bucket=self.bucket,
                Key=name,
                Body=io.BytesIO(fileobject)
            )
            return True
        except Exception as err:
            raise HTTPException(status_code=400, detail=str(err))   

    async def list_files(self, user_prefix: str):
        """
        List files from S3
        """
        try:
            # Create bucket if it doesn't exist
            try:
                self.s3_client.head_bucket(Bucket=self.bucket)
            except ClientError:
                self.s3_client.create_bucket(Bucket=self.bucket)

            # List objects with prefix
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket,
                Prefix=user_prefix
            )
            
            files = []
            if 'Contents' in response:
                files = [obj['Key'].split("/")[1] for obj in response['Contents']]            
            return files
        except Exception as err:
            raise HTTPException(status_code=400, detail=str(err))

    async def read_file(self, name):
        """
        Read file from S3
        """
        try:
            # Check if bucket exists
            try:
                self.s3_client.head_bucket(Bucket=self.bucket)
            except ClientError:
                raise HTTPException(
                    status_code=400,
                    detail="Bucket not found or permissions issue",
                )

            # Get object
            response = self.s3_client.get_object(Bucket=self.bucket, Key=name)
            return response['Body']
        except Exception as err:
            raise HTTPException(status_code=400, detail=str(err))

    async def generate_link(self, object_key: str):
        try:
            # Generate a pre-signed URL with a default expiry of 7 days (604800 seconds)
            presigned_url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket, 'Key': object_key},
                ExpiresIn=604800
            )
            return presigned_url

        except ClientError as e:
            return {"error": str(e)}

    async def delete_file(self, name):
        """
        Delete file from S3
        """
        try:
            # Check if bucket exists
            try:
                self.s3_client.head_bucket(Bucket=self.bucket)
            except ClientError:
                raise HTTPException(
                    status_code=400,
                    detail="Bucket not found or permissions issue",
                )
            
            # Delete object
            self.s3_client.delete_object(Bucket=self.bucket, Key=name)
            return True
        except Exception as err:
            print(err)
            raise HTTPException(status_code=400, detail=str(err))

    async def create_folder(self, name="", path=""):
        try:
            # Create bucket if it doesn't exist
            try:
                self.s3_client.head_bucket(Bucket=self.bucket)
            except ClientError:
                self.s3_client.create_bucket(Bucket=self.bucket)
                # Verify bucket was created
                try:
                    self.s3_client.head_bucket(Bucket=self.bucket)
                    return True
                except ClientError:
                    return False
            
            # Create folder by creating an empty object with folder marker
            object_name = f"{name}/.info"
            if path != "":
                object_name = f"{path}/{object_name}"
            
            # Create empty object in bucket to simulate folder
            self.s3_client.put_object(
                Bucket=self.bucket,
                Key=object_name,
                Body=BytesIO(b"")
            )
            return True
        except Exception as err:
            print(err)
            raise HTTPException(status_code=400, detail=str(err))

    
s3_client = S3Service()
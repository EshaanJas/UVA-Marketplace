import io
import uuid
import os
from PIL import Image

import boto3
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.core.files.base import ContentFile


def save_image_with_thumbnail(uploaded_file, prefix='uploads', thumb_size=(400, 400)):
    """
    Save an uploaded image and a generated thumbnail.

    Behavior:
    - If AWS_STORAGE_BUCKET_NAME is set, upload original + thumbnail to S3 using boto3 and return public S3 URLs.
    - Otherwise, save to local MEDIA_ROOT using FileSystemStorage and return the accessible URLs (using MEDIA_URL).

    Returns: dict {
       'url': <original_url>,
       'thumbnail_url': <thumb_url>,
       'name': <stored_filename_or_key>,
       'thumb_name': <stored_thumb_filename_or_key>
    }
    """
    # normalize prefix (no leading/trailing slashes)
    prefix = prefix.strip("/")

    # build filenames
    orig_ext = (uploaded_file.name.split('.')[-1] or 'jpg').lower()
    orig_name = f"{prefix}/{uuid.uuid4().hex}.{orig_ext}"
    thumb_name = f"{prefix}/{uuid.uuid4().hex}_thumb.jpg"

    bucket = getattr(settings, 'AWS_STORAGE_BUCKET_NAME', None)
    content_type = getattr(uploaded_file, 'content_type', 'application/octet-stream')

    # generate thumbnail in memory
    try:
        uploaded_file.seek(0)
    except Exception:
        pass

    img = Image.open(uploaded_file)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    img.thumbnail(thumb_size)

    thumb_buf = io.BytesIO()
    img.save(thumb_buf, format='JPEG', quality=85)
    thumb_buf.seek(0)

    # rewind original file for saving/uploading
    try:
        uploaded_file.seek(0)
    except Exception:
        pass

    if bucket:
        # Upload to S3
        s3 = boto3.client(
            's3',
            aws_access_key_id=getattr(settings, 'AWS_ACCESS_KEY_ID', None),
            aws_secret_access_key=getattr(settings, 'AWS_SECRET_ACCESS_KEY', None),
            region_name=getattr(settings, 'AWS_S3_REGION_NAME', None),
        )

        # ensure content type set for original and thumbnail
        try:
            s3.upload_fileobj(uploaded_file, bucket, orig_name, ExtraArgs={'ContentType': content_type})
            s3.upload_fileobj(thumb_buf, bucket, thumb_name, ExtraArgs={'ContentType': 'image/jpeg'})
        except Exception as e:
            # On error, raise to caller for handling/logging
            raise

        url = f"https://{bucket}.s3.amazonaws.com/{orig_name}"
        thumb_url = f"https://{bucket}.s3.amazonaws.com/{thumb_name}"
        stored_name = orig_name
        stored_thumb_name = thumb_name
    else:
        # Save to local MEDIA_ROOT
        fs = FileSystemStorage(location=str(settings.MEDIA_ROOT), base_url=getattr(settings, 'MEDIA_URL', '/media/'))
        saved_orig = fs.save(orig_name, uploaded_file)
        # thumb_buf currently a BytesIO; read for ContentFile
        thumb_content = ContentFile(thumb_buf.read())
        saved_thumb = fs.save(thumb_name, thumb_content)

        url = fs.url(saved_orig)
        thumb_url = fs.url(saved_thumb)
        # saved_orig/saved_thumb are the storage names
        stored_name = saved_orig
        stored_thumb_name = saved_thumb

    return {
        'url': url,
        'thumbnail_url': thumb_url,
        'name': stored_name,
        'thumb_name': stored_thumb_name,
    }
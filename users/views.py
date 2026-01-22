from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.conf import settings
from django.http import JsonResponse, HttpResponseBadRequest
import boto3
import uuid
import logging
import os

logger = logging.getLogger(__name__)

from .models import UserProfile
from .forms import ProfileEditForm
from listings.models import Listing


def home(request):
    profile = None
    if request.user.is_authenticated:
        try:
            profile = request.user.userprofile
        except UserProfile.DoesNotExist:
            profile = None

    # show recent public listings on the dashboard
    recent_listings = Listing.objects.filter(is_public=True).select_related('seller').prefetch_related('images')[:12]

    return render(request, 'users/home.html', {'profile': profile, 'listings': recent_listings})


@login_required
def profile(request):
    profile = None
    try:
        profile = request.user.userprofile
    except UserProfile.DoesNotExist:
        profile = None

    listings_qs = Listing.objects.filter(seller=request.user).select_related('seller').prefetch_related('images')[:12]

    return render(request, 'users/profile.html', {
        'user': request.user,
        'profile': profile,
        'listings': listings_qs,
    })


@login_required
def edit_profile(request):
    try:
        profile = request.user.userprofile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)
    
    if request.method == 'POST':
        form = ProfileEditForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ProfileEditForm(instance=profile)
    
    return render(request, 'users/edit_profile.html', {
        'form': form,
        'profile': profile,
    })


def is_staff_user(user):
    return user.is_staff


@user_passes_test(is_staff_user)
def admin_dashboard(request):
    from django.contrib.auth import get_user_model

    User = get_user_model()
    users = User.objects.all().order_by('-date_joined')

    return render(request, 'users/admin_dashboard.html', {'users': users})


@user_passes_test(is_staff_user)
def delete_user(request, user_id):
    from django.contrib.auth import get_user_model

    User = get_user_model()

    if request.method == 'POST':
        try:
            user = User.objects.get(pk=user_id)
            if request.user.pk == user.pk:
                messages.error(request, "You cannot delete your own account.")
            else:
                user.delete()
                messages.success(request, "User deleted successfully.")
        except User.DoesNotExist:
            messages.error(request, "User not found.")
    else:
        messages.info(request, "No action taken. Use POST to delete users.")

    return redirect('admin_dashboard')


@login_required
def change_avatar(request):
    """
    Handle avatar uploads.
    - Accept regular POST (redirect) and AJAX POST (returns JSON).
    - S3 upload when AWS_STORAGE_BUCKET_NAME present.
    """
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest'
    if request.method != 'POST':
        return render(request, 'users/change_avatar.html')

    avatar = request.FILES.get('avatar')
    if not avatar:
        msg = "No file uploaded."
        if is_ajax:
            return JsonResponse({'status': 'error', 'message': msg}, status=400)
        messages.error(request, msg)
        return redirect('change_avatar')

    if not avatar.content_type.startswith('image/'):
        msg = "Uploaded file must be an image."
        if is_ajax:
            return JsonResponse({'status': 'error', 'message': msg}, status=400)
        messages.error(request, msg)
        return redirect('change_avatar')

    max_size = int(getattr(settings, 'MAX_AVATAR_SIZE', 2 * 1024 * 1024))  # default 2MB
    if avatar.size > max_size:
        msg = f"Image too large (max {max_size} bytes)."
        if is_ajax:
            return JsonResponse({'status': 'error', 'message': msg}, status=400)
        messages.error(request, msg)
        return redirect('change_avatar')

    ext = avatar.name.split('.')[-1].lower()
    key = f"avatars/{request.user.pk}/{uuid.uuid4().hex}.{ext}"

    bucket = getattr(settings, 'AWS_STORAGE_BUCKET_NAME', None)

    if bucket:
        s3 = boto3.client(
            's3',
            aws_access_key_id=getattr(settings, 'AWS_ACCESS_KEY_ID', None),
            aws_secret_access_key=getattr(settings, 'AWS_SECRET_ACCESS_KEY', None),
            region_name=getattr(settings, 'AWS_S3_REGION_NAME', None),
        )

        extra_args = {'ContentType': avatar.content_type}

        try:
            s3.upload_fileobj(avatar, bucket, key, ExtraArgs=extra_args)
        except Exception as e:
            err_text = str(e)
            logger.exception("S3 upload failed")
            if is_ajax:
                return JsonResponse({'status': 'error', 'message': err_text}, status=500)
            messages.error(request, f"Upload failed: {err_text}")
            return redirect('change_avatar')

        url = f"https://{bucket}.s3.amazonaws.com/{key}"

    try:
        profile = request.user.userprofile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)

    profile.avatar_url = url
    profile.save()

    if is_ajax:
        return JsonResponse({'status': 'ok', 'url': url})

    messages.success(request, "Avatar updated.")
    return redirect('profile')

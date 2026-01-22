from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.db.models import Q
from django.urls import reverse
from listings.models import Listing
from .models import Message

@login_required
def inbox(request):
    messages = Message.objects.filter(receiving_user=request.user)
    return render(request, 'messaging/inbox.html', {'messages': messages})

@login_required
def sent_messages(request):
    messages = Message.objects.filter(sending_user=request.user)
    return render(request, 'messaging/sent.html', {'messages': messages})

@login_required
def send_message(request, username):
    recipient = get_object_or_404(User, username=username)
    if request.method == 'POST':
        body = request.POST.get('body')
        subject = request.POST.get('subject', '')
        # optional listing id passed from listing pages
        listing = None
        listing_id = request.POST.get('listing_id') or request.GET.get('listing_id')
        if listing_id:
            try:
                listing = get_object_or_404(Listing, pk=listing_id)
            except Exception:
                listing = None

        msg = Message.objects.create(
            sending_user=request.user,
            receiving_user=recipient,
            listing=listing,
            body=body,
            subject=subject
        )

        is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.META.get('HTTP_ACCEPT', '')
        if is_ajax:
            sender_profile = getattr(msg.sending_user, 'userprofile', None)
            sending_avatar = sender_profile.avatar_url if sender_profile and sender_profile.avatar_url else '/static/img/avatar-default.svg'
            listing_id = msg.listing.id if getattr(msg, 'listing', None) else None
            return JsonResponse({
                'id': msg.id,
                'sending_user': msg.sending_user.username,
                'sending_user_avatar': sending_avatar,
                'receiving_user': msg.receiving_user.username,
                'subject': msg.subject,
                'body': msg.body,
                'timestamp': msg.timestamp.isoformat(),
                'listing_id': listing_id,
            })
        return redirect('messaging:inbox')
    return render(request, 'messaging/send.html', {'recipient': recipient})

@login_required
def conversations_list(request):
    msgs = Message.objects.filter(Q(sending_user=request.user) | Q(receiving_user=request.user)).order_by('-timestamp')
    seen = set()
    convos = []
    for m in msgs:
        other = m.receiving_user if m.sending_user == request.user else m.sending_user
        if other.username in seen:
            continue
        seen.add(other.username)
        other_profile = getattr(other, 'userprofile', None)
        avatar = other_profile.avatar_url if other_profile and other_profile.avatar_url else '/static/img/avatar-default.svg'
        # Prefer the most recent message in this conversation that references a listing.
        listing_msg = Message.objects.filter(
            (Q(sending_user=request.user) & Q(receiving_user=other)) |
            (Q(sending_user=other) & Q(receiving_user=request.user)),
            listing__isnull=False
        ).order_by('-timestamp').first()
        if listing_msg and getattr(listing_msg, 'listing', None):
            listing = listing_msg.listing
            listing_id = listing.id
            listing_title = getattr(listing, 'title', None)
            # attempt to get a thumbnail_url from listing.image_info or images relation
            thumb = None
            try:
                img_info = getattr(listing, 'image_info', None)
                if img_info and isinstance(img_info, (list, tuple)) and img_info:
                    thumb = img_info[0].get('thumbnail_url') or img_info[0].get('url')
            except Exception:
                thumb = None
            # fallback if Listing has images related via listing.images.first().thumbnail_url
            if not thumb:
                try:
                    first_img = listing.images.first()
                    if first_img:
                        thumb = getattr(first_img, 'thumbnail_url', None) or getattr(first_img, 'url', None)
                except Exception:
                    thumb = None
            listing_thumbnail_url = thumb or None
            listing_price = getattr(listing, 'price', None)
        else:
            listing_id = None
            listing_title = None
            listing_thumbnail_url = None
            listing_price = None
        # count unread messages in this conversation for the current user
        unread_count = Message.objects.filter(sending_user=other, receiving_user=request.user, is_read=False).count()
        convos.append({
            'username': other.username,
            'avatar': avatar,
            'last_message': m.body,
            'subject': m.subject,
            'timestamp': m.timestamp.isoformat(),
            'listing_id': listing_id,
            'listing_title': listing_title,
            'listing_thumbnail_url': listing_thumbnail_url,
            'listing_price': listing_price,
            'unread_count': unread_count,
        })
    return JsonResponse(convos, safe=False)

@login_required
def conversation_detail(request, username):
    other = get_object_or_404(User, username=username)

    # mark unread messages from the other user as read when the conversation is opened
    try:
        Message.objects.filter(sending_user=other, receiving_user=request.user, is_read=False).update(is_read=True)
    except Exception:
        # best-effort: ignore failures to avoid breaking the API
        pass

    msgs = Message.objects.filter(
        (Q(sending_user=request.user) & Q(receiving_user=other)) |
        (Q(sending_user=other) & Q(receiving_user=request.user))
    ).order_by('timestamp')
    data = []
    for m in msgs:
        sender_profile = getattr(m.sending_user, 'userprofile', None)
        sending_avatar = sender_profile.avatar_url if sender_profile and sender_profile.avatar_url else '/static/img/avatar-default.svg'
        listing_id = m.listing.id if getattr(m, 'listing', None) else None
        listing_title = None
        listing_thumbnail_url = None
        listing_price = None
        if getattr(m, 'listing', None):
            listing = m.listing
            listing_title = getattr(listing, 'title', None)
            listing_price = getattr(listing, 'price', None)
            # try listing.image_info first (expected to be a list of dicts)
            try:
                img_info = getattr(listing, 'image_info', None)
                if img_info and isinstance(img_info, (list, tuple)) and len(img_info) > 0:
                    listing_thumbnail_url = img_info[0].get('thumbnail_url') or img_info[0].get('url')
            except Exception:
                listing_thumbnail_url = None
            # fallback to related images manager (e.g., listing.images.first())
            if not listing_thumbnail_url:
                try:
                    first_img = listing.images.first()
                    if first_img:
                        listing_thumbnail_url = getattr(first_img, 'thumbnail_url', None) or getattr(first_img, 'url', None)
                except Exception:
                    listing_thumbnail_url = None
        data.append({
            'id': m.id,
            'from': m.sending_user.username,
            'sending_user_avatar': sending_avatar,
            'to': m.receiving_user.username,
            'subject': m.subject,
            'body': m.body,
            'timestamp': m.timestamp.isoformat(),
            'listing_id': listing_id,
            'listing_title': listing_title,
            'listing_thumbnail_url': listing_thumbnail_url,
            'listing_price': listing_price,
            'is_read': m.is_read,
        })
    return JsonResponse(data, safe=False)

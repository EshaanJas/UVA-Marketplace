from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponseBadRequest, Http404
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .models import Listing, ListingImage
from .forms import ListingForm
import filestorage.utils as fs_utils


def index(request):
    """
    Show public listings in a responsive grid with optional search and category filtering.

    Query params:
      - q: search term applied to title and description (case-insensitive substring)
      - category: exact category match (case-insensitive)
    """
    from django.db.models import Q

    q = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    # optional: filter listings by seller (username or numeric id) when viewing a user's profile "See all"
    seller_q = request.GET.get('seller', '').strip()
    
    qs = Listing.objects.filter(is_public=True).select_related('seller').prefetch_related('images')
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
    if category:
        qs = qs.filter(category__iexact=category)
    if seller_q:
        # support numeric PK or username
        if seller_q.isdigit():
            qs = qs.filter(seller__pk=int(seller_q))
        else:
            qs = qs.filter(seller__username__iexact=seller_q)

    listings = qs.order_by('-created_at')[:50]

    # categories for the UI (pull from form choices if available)
    try:
        from .forms import CATEGORY_CHOICES
        categories = [c for c in CATEGORY_CHOICES if c and c[0]]
    except Exception:
        categories = []

    return render(request, 'marketplace/listing_grid.html', {
        'listings': listings,
        'q': q,
        'category': category,
        'categories': categories,
    })


def detail(request, pk):
    """
    Listing detail with precomputed image_info for carousel rendering.
    """
    listing = get_object_or_404(Listing.objects.prefetch_related('images'), pk=pk)
    
    if not listing.is_public:
        if not request.user.is_authenticated or (listing.seller != request.user and not request.user.is_staff):
            raise Http404()
    
    images = listing.image_info()
    return render(request, 'marketplace/listing_detail.html', {'listing': listing, 'images': images})


@require_POST
@login_required
def upload_image(request):
    """
    Endpoint to accept an image upload, generate a thumbnail, and return public URLs.
    This separates the upload/thumbnail pipeline from the ListingImage creation to keep the flow simple.
    Frontend can then attach the returned URLs to a listing via subsequent API call.
    """
    uploaded = request.FILES.get('file') or request.FILES.get('image') or None
    if not uploaded:
        return HttpResponseBadRequest("No file uploaded (expected field 'file' or 'image').")

    try:
        result = fs_utils.save_image_with_thumbnail(uploaded, prefix='listings', thumb_size=(400, 400))
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)

    return JsonResponse({
        'status': 'ok',
        'url': result.get('url'),
        'thumbnail_url': result.get('thumbnail_url'),
        'name': result.get('name'),
        'thumb_name': result.get('thumb_name'),
    })


@require_POST
@login_required
def attach_image(request):
    """
    Attach an image (by public URL) to a listing.

    Accepts form-encoded POST fields:
      - listing_id (required)
      - url or image_url (required)
      - thumbnail_url or thumb_url (optional)
      - alt (optional)

    Returns JSON with created ListingImage id and urls.
    """
    listing_id = request.POST.get('listing_id')
    url = request.POST.get('url') or request.POST.get('image_url')
    thumb = request.POST.get('thumbnail_url') or request.POST.get('thumb_url') or ''
    alt = request.POST.get('alt', '')

    if not listing_id or not url:
        return HttpResponseBadRequest("Missing listing_id or url.")

    try:
        listing = Listing.objects.get(pk=listing_id)
    except Listing.DoesNotExist:
        return HttpResponseBadRequest("Listing not found.")

    # simple permission: only seller or staff can attach images
    if listing.seller and listing.seller != request.user and not request.user.is_staff:
        return JsonResponse({'status': 'error', 'message': 'Forbidden'}, status=403)

    img = ListingImage.objects.create(
        listing=listing,
        external_url=url,
        external_thumbnail_url=thumb,
        alt_text=alt
    )

    return JsonResponse({
        'status': 'ok',
        'id': img.pk,
        'url': img.url,
        'thumbnail_url': img.thumbnail_url,
    })


@login_required
def create_listing(request):
    if request.method == 'POST':
        form = ListingForm(request.POST)
        if form.is_valid():
            listing = form.save(commit=False)
            listing.seller = request.user
            listing.save()
            image_urls = request.POST.getlist('image_urls')
            thumbnail_urls = request.POST.getlist('thumbnail_urls')
            for idx, url in enumerate(image_urls):
                thumb_url = thumbnail_urls[idx] if idx < len(thumbnail_urls) else ''
                ListingImage.objects.create(
                    listing=listing,
                    external_url=url,
                    external_thumbnail_url=thumb_url,
                    order=idx
                )
            return redirect(listing.get_absolute_url())
    else:
        form = ListingForm()
    seller_name = request.user.get_full_name() if request.user.is_authenticated else request.user.username if request.user and getattr(request.user, 'username', None) else ''
    return render(request, 'marketplace/listing_form.html', {
        'form': form,
        'action': 'Create',
        'seller_name': seller_name,
        'existing_images': [],  # no existing images for create
    })

@login_required
def edit_listing(request, pk):
    """
    Edit an existing listing. Image uploads are handled via the separate upload/attach endpoints
    and the client posts image_urls/thumbnail_urls with the form. After save, redirect back to detail.
    """
    listing = get_object_or_404(Listing, pk=pk)
    # permission: only seller or staff may edit
    if listing.seller and listing.seller != request.user and not request.user.is_staff:
        return HttpResponseBadRequest("Forbidden")

    if listing.is_sold:
        messages.error(request, "You cannot edit a listing that has already been sold.")
        return redirect(listing.get_absolute_url())

    if request.method == 'POST':
        form = ListingForm(request.POST, instance=listing)
        if form.is_valid():
            listing = form.save()
            existing_image_urls = set(img['url'] for img in listing.image_info())
            
            # attach only newly uploaded images (not already in the listing)
            image_urls = request.POST.getlist('image_urls')
            thumbnail_urls = request.POST.getlist('thumbnail_urls')
            # append new images after existing ones
            base_order = ListingImage.objects.filter(listing=listing).count()
            new_image_count = 0
            for idx, url in enumerate(image_urls):
                if url in existing_image_urls:
                    continue
                thumb_url = thumbnail_urls[idx] if idx < len(thumbnail_urls) else ''
                ListingImage.objects.create(
                    listing=listing,
                    external_url=url,
                    external_thumbnail_url=thumb_url,
                    order=base_order + new_image_count
                )
                new_image_count += 1
            return redirect(listing.get_absolute_url())
    else:
        form = ListingForm(instance=listing)

    seller_name = request.user.get_full_name() if request.user.is_authenticated else request.user.username if request.user and getattr(request.user, 'username', None) else ''
    return render(request, 'marketplace/listing_form.html', {
        'form': form,
        'action': 'Save',
        'seller_name': seller_name,
        'existing_images': listing.image_info(),
        'listing': listing,
    })

@login_required
def delete_listing(request, pk):
    """
    Delete a listing. Must be POST (triggered by a form button in the edit page).
    """
    if request.method != 'POST':
        return HttpResponseBadRequest("Invalid method")
    listing = get_object_or_404(Listing, pk=pk)
    # permission: only seller or staff can delete
    if listing.seller and listing.seller != request.user and not request.user.is_staff:
        return HttpResponseBadRequest("Forbidden")
    listing.delete()
    return redirect('listings:index')

@login_required
def mark_sold(request, pk):
    """
    Toggle sold status for a listing. Only the seller or staff may mark a listing sold/unsold.
    Expects POST.
    """
    if request.method != 'POST':
        return HttpResponseBadRequest("Invalid method")
    listing = get_object_or_404(Listing, pk=pk)
    # permission: only seller or staff can mark sold
    if listing.seller and listing.seller != request.user and not request.user.is_staff:
        return HttpResponseBadRequest("Forbidden")
    from django.utils import timezone
    # toggle sold status
    if not listing.is_sold:
        listing.is_sold = True
        listing.sold_at = timezone.now()
    else:
        listing.is_sold = False
        listing.sold_at = None
    listing.save()
    return redirect(listing.get_absolute_url())

@login_required
def mark_private(request, pk):
    """
    Toggle private status for a listing. Only the seller or staff may mark a listing private/public.
    Expects POST.
    """
    if request.method != 'POST':
        return HttpResponseBadRequest("Invalid method")
    # Use pk only for the query, don't filter by is_public since the seller needs to see their private listings
    listing = get_object_or_404(Listing, pk=pk)
    # permission: only seller or staff can toggle private
    if listing.seller and listing.seller != request.user and not request.user.is_staff:
        return HttpResponseBadRequest("Forbidden")
    # toggle is_public status
    listing.is_public = not listing.is_public
    listing.save()
    return redirect(listing.get_absolute_url())

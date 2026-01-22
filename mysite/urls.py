"""
URL configuration for mysite project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from users import views as user_views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Custom management/dashboard routes for site staff (custom admin UI)
    path('manage/users/', user_views.admin_dashboard, name='admin_dashboard'),
    path('manage/users/delete/<int:user_id>/', user_views.delete_user, name='delete_user'),
    path('accounts/', include('allauth.urls')),
    path('', user_views.home, name='home'),
    path('profile/', user_views.profile, name='profile'),
    path('profile/edit/', user_views.edit_profile, name='edit_profile'),
    path('profile/avatar/', user_views.change_avatar, name='change_avatar'),
    path('messaging/', include('messaging.urls')),
    path('listings/', include('listings.urls')),
    path('storage/', include('filestorage.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
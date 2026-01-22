from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('profile/', views.profile, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('profile/avatar/', views.change_avatar, name='change_avatar'),
    path('manage/users/', views.admin_dashboard, name='admin_dashboard'),
    path('manage/users/delete/<int:user_id>/', views.delete_user, name='delete_user'),
]
from django.urls import path
from . import views
 
app_name = 'listings'
 
urlpatterns = [
    path('', views.index, name='index'),
    path('upload/', views.upload_image, name='upload_image'),
    path('attach/', views.attach_image, name='attach_image'),
    path('create/', views.create_listing, name='create'),
    path('<int:pk>/', views.detail, name='detail'),
    path('<int:pk>/edit/', views.edit_listing, name='edit'),
    path('<int:pk>/delete/', views.delete_listing, name='delete'),
    path('<int:pk>/mark-sold/', views.mark_sold, name='mark_sold'),
    path('<int:pk>/mark-private/', views.mark_private, name='mark_private'),
]
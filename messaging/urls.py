from django.urls import path
from . import views

app_name = 'messaging'

urlpatterns = [
    path('send/<str:username>/', views.send_message, name='send'),

    # API endpoints used by the chat popup
    path('api/conversations/', views.conversations_list, name='conversations_list'),
    path('api/conversations/<str:username>/', views.conversation_detail, name='conversation_detail'),
]

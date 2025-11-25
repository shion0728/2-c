from django.urls import path
from django.contrib.auth import views as auth_views
from django.views.generic.base import RedirectView
from . import views

urlpatterns = [
    path('', RedirectView.as_view(url='/register/', permanent=False)),
    path('home/', views.top_page, name='top'),
    path('measure/', views.measure, name='measure'),
    path('upload/', views.upload_audio, name='upload'),
    path('graph/<int:record_id>/', views.graph_page, name='graph'),
    path('timeline/', views.timeline, name='timeline'),
    path('timeline/create/', views.timeline_create, name='timeline_create'),
    path('timeline/<int:diary_id>/delete/', views.timeline_delete_confirm, name='timeline_delete'),
    path('timeline/<int:diary_id>/delete/confirm/', views.timeline_delete_execute, name='timeline_delete_execute'),
    path('diary/<int:diary_id>/edit/', views.diary_edit, name='diary_edit'),
    path('diary/<int:diary_id>/delete/', views.diary_delete, name='diary_delete'),
    path('follow/<int:user_id>/toggle/', views.follow_toggle, name='follow_toggle'),
    path('like/<int:diary_id>/toggle/', views.like_toggle, name='like_toggle'),
    path('ai/', views.ai_advice, name='ai_advice'),
    path('register/', views.register, name='register'),
    path('profile/', views.profile_page, name='profile'),
    path('login/', auth_views.LoginView.as_view(template_name='sleeptrack/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='top'), name='logout'),
    path('contact/', views.contact_page, name='contact'),
]
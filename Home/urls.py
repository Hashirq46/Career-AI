from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="home"),
    path("index/", views.index),
    path("index.html", views.index),
    path("home/", views.index),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.register, name="register"),
    path("api/chat/", views.ai_chat_api, name="ai_chat_api"),
    path("api/profile/", views.user_profile_api, name="user_profile_api"),
]
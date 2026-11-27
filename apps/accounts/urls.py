from django.contrib.auth.decorators import login_required
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
urlpatterns = [path('register/', views.register, name='register'), path('login/', views.ThrottledLoginView.as_view(), name='login'), path('logout/', auth_views.LogoutView.as_view(), name='logout'), path('profile/', views.profile, name='profile'), path('profile/edit/', views.profile_edit, name='profile_edit'), path('profile/password/', login_required(views.PasswordChange.as_view()), name='password_change')]

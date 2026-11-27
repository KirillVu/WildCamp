from django.contrib.sitemaps.views import sitemap
from django.urls import path

from . import views
from .sitemaps import CategorySitemap, ProductSitemap, StaticPagesSitemap

sitemaps = {"static": StaticPagesSitemap, "categories": CategorySitemap, "products": ProductSitemap}

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("contacts/", views.contacts, name="contacts"),
    path("delivery/", views.delivery, name="delivery"),
    path("brand/", views.brand, name="brand"),
    path("privacy/", views.privacy, name="privacy"),
    path("offer/", views.offer, name="offer"),
    path("robots.txt", views.robots_txt, name="robots"),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="sitemap"),
    path("health/", views.health, name="health"),
]

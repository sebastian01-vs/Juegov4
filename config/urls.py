from django.contrib import admin
from django.urls import path

from backend.views import vista_ranking

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", vista_ranking, name="ranking"),
]

from django.contrib import admin
from django.urls import path, re_path

from core.views import api, index

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/<str:endpoint>", api),
    re_path(r"^(?!(?:api|admin|assets|static)(?:/|$))[^.]*$", index),
]
